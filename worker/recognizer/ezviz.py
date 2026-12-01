"""EZVIZ Open Platform: token, live stream address, snapshot capture."""

from __future__ import annotations

import logging
import threading
import time

import httpx

log = logging.getLogger("ezviz")

QUOTA_CODE = "10007"          # "Call times reach the upper-limit" (account daily quota)
QUOTA_PAUSE_SECONDS = 30 * 60


class EzvizError(RuntimeError):
    def __init__(self, code: str, msg: str):
        self.code = code
        super().__init__("Video encryption is on — turn it off in the EZVIZ app" if code == "60019" else f"EZVIZ {code}: {msg}")


class Ezviz:
    def __init__(self, key: str, secret: str, base: str, daily_budget: int = 9000, capture_budget: int = 500):
        self.key, self.secret, self.base = key, secret, base
        # Free plan: 10,000 general calls/day and, separately, 1,000 photo captures/day.
        self.budget = {"general": daily_budget, "capture": capture_budget}
        self.http = httpx.Client(timeout=20)
        self._token: str | None = None
        self._domain = base
        self._expires = 0.0
        self._lock = threading.Lock()
        self._qlock = threading.Lock()
        self._blocked_until = {"general": 0.0, "capture": 0.0}
        self._day = ""
        self._calls = {"general": 0, "capture": 0}
        self._live: dict[tuple[str, int], tuple[str, float]] = {}  # (serial, channel) → (url, expires)

    def _post(self, url: str, fields: dict, kind: str = "general") -> dict:
        self._spend(kind)
        r = self.http.post(url, data=fields)
        r.raise_for_status()
        j = r.json()
        code = str(j.get("code"))
        if code == QUOTA_CODE:
            with self._qlock:
                self._blocked_until[kind] = time.time() + QUOTA_PAUSE_SECONDS
            log.warning("EZVIZ daily %s limit reached — pausing %s calls for %d min", kind, kind, QUOTA_PAUSE_SECONDS // 60)
        if code != "200":
            raise EzvizError(code, str(j.get("msg")))
        return j.get("data") or {}

    def _spend(self, kind: str) -> None:
        """Counts calls against our own daily budget and refuses while EZVIZ has us rate-limited."""
        with self._qlock:  # separate lock: token() already holds self._lock while posting
            now = time.time()
            if now < self._blocked_until[kind]:
                left = int(self._blocked_until[kind] - now) // 60 + 1
                raise EzvizError(QUOTA_CODE, f"daily {kind} limit reached, paused {left} more min")
            day = time.strftime("%Y-%m-%d", time.gmtime(now))
            if day != self._day:
                self._day, self._calls = day, {"general": 0, "capture": 0}
            if self._calls[kind] >= self.budget[kind]:
                raise EzvizError(QUOTA_CODE, f"worker's own daily {kind} budget of {self.budget[kind]} used (resets 00:00 UTC)")
            self._calls[kind] += 1

    def usage(self) -> dict:
        with self._qlock:
            return dict(self._calls)

    def token(self) -> tuple[str, str]:
        with self._lock:
            if not self._token or self._expires - time.time() < 3600:
                d = self._post(f"{self.base}/api/lapp/token/get", {"appKey": self.key, "appSecret": self.secret})
                self._token = d["accessToken"]
                self._domain = d.get("areaDomain") or self.base
                self._expires = d.get("expireTime", 0) / 1000 or time.time() + 6 * 86400
            return self._token, self._domain

    def call(self, path: str, kind: str = "general", **fields) -> dict:
        tok, dom = self.token()
        try:
            return self._post(f"{dom}{path}", {"accessToken": tok, **fields}, kind)
        except EzvizError as e:
            if e.code in ("10001", "10002"):
                with self._lock:
                    self._token = None
                tok, dom = self.token()
                return self._post(f"{dom}{path}", {"accessToken": tok, **fields}, kind)
            raise

    def hls_url(self, serial: str, channel: int, fresh: bool = False) -> str:
        """Live HLS address, reused until 10 min before it expires (one API call per camera per day)."""
        key = (serial, channel)
        hit = self._live.get(key)
        if hit and not fresh and hit[1] - time.time() > 600:
            return hit[0]
        d = self.call("/api/lapp/v2/live/address/get", deviceSerial=serial, channelNo=channel, protocol=2, quality=1,
                      expireTime=86400)
        expires = (d.get("expireTime") or 0) / 1000 if isinstance(d.get("expireTime"), (int, float)) else 0
        self._live[key] = (d["url"], expires or time.time() + 86400)
        return d["url"]

    def check_live(self, url: str) -> None:
        """EZVIZ answers a refused stream with a playlist holding one error clip (…/ErrCode/9053_0.ts).
        No API call: reads the playlist only."""
        text = self.http.get(url, follow_redirects=True).text
        if "/ErrCode/" in text:
            code = text.split("/ErrCode/", 1)[1].split("_", 1)[0].split(".", 1)[0]
            raise EzvizError(code, "live stream refused (EZVIZ sends an error clip instead of video)")

    def capture(self, serial: str, channel: int) -> bytes:
        d = self.call("/api/lapp/device/capture", "capture", deviceSerial=serial, channelNo=channel)
        r = self.http.get(d["picUrl"])
        r.raise_for_status()
        return r.content
