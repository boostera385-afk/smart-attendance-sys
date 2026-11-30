"""Shift windows: the worker only streams cameras around shift start/end (EZVIZ free plan = 1 Mbps).

Windows are derived from the active employees' shifts:
  fixed     [start - before_start, start + after_start]  and  [end - before_end, end + after_end]
  flexible  [start - before_start, end + after_end]   (people may arrive any time in the range)
A shift whose end <= start crosses midnight; it belongs to the day it starts.
No shifts at all → always active (never silently stop recognising).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass


@dataclass(frozen=True)
class Margins:
    before_start: int = 60   # minutes
    after_start: int = 120
    before_end: int = 30
    after_end: int = 180


def _t(v: str) -> dt.time:
    return dt.time.fromisoformat(v[:8])


def windows_for(shifts: list[dict], day: dt.date, m: Margins) -> list[tuple[dt.datetime, dt.datetime]]:
    """Naive local-time windows for shifts that START on `day`. Each shift: kind, start_time, end_time, days."""
    out = []
    for s in shifts:
        days = s.get("days") or [1, 2, 3, 4, 5, 6, 7]
        if day.isoweekday() not in days:
            continue
        start = dt.datetime.combine(day, _t(s["start_time"]))
        end = dt.datetime.combine(day, _t(s["end_time"]))
        if end <= start:
            end += dt.timedelta(days=1)
        mins = lambda n: dt.timedelta(minutes=n)  # noqa: E731
        if s.get("kind") == "flexible":
            out.append((start - mins(m.before_start), end + mins(m.after_end)))
        else:
            out.append((start - mins(m.before_start), start + mins(m.after_start)))
            out.append((end - mins(m.before_end), end + mins(m.after_end)))
    return out


def is_active(shifts: list[dict], now_local: dt.datetime, m: Margins) -> bool:
    if not shifts:
        return True
    now = now_local.replace(tzinfo=None)
    for day in (now.date() - dt.timedelta(days=1), now.date()):  # yesterday: overnight shifts
        if any(a <= now <= b for a, b in windows_for(shifts, day, m)):
            return True
    return False


def next_change(shifts: list[dict], now_local: dt.datetime, m: Margins) -> str:
    """Human hint for logs/camera status: when the next window opens (HH:MM) or '' if unknown."""
    now = now_local.replace(tzinfo=None)
    starts = sorted(a for d in range(-1, 3) for a, _ in windows_for(shifts, now.date() + dt.timedelta(days=d), m) if a > now)
    return starts[0].strftime("%a %H:%M") if starts else ""


def active_shifts(shift_rows: list[dict], assignments: list[dict], overrides: list[dict], active_emps: set[str],
                  today: dt.date) -> list[dict]:
    """Shifts that can apply to active employees around `today`: personal shifts, current assignments, overrides."""
    by_id = {s["id"]: s for s in shift_rows}
    picked: dict[str, dict] = {}
    for s in shift_rows:
        if s.get("employee_id") in active_emps:
            picked[f"{s['id']}:{sorted(s.get('working_days') or [])}"] = {**s, "days": s.get("working_days")}
    for a in assignments:
        s = by_id.get(a["shift_id"])
        if not s or a["employee_id"] not in active_emps:
            continue
        frm = dt.date.fromisoformat(a["effective_from"])
        to = dt.date.fromisoformat(a["effective_to"]) if a.get("effective_to") else None
        if frm <= today + dt.timedelta(days=1) and (to is None or to >= today - dt.timedelta(days=1)):
            days = a.get("days") or s.get("working_days")
            picked[f"{s['id']}:{sorted(days or [])}"] = {**s, "days": days}
    for o in overrides:
        s = by_id.get(o["shift_id"])
        if s and o["employee_id"] in active_emps:
            picked[f"o:{o['work_date']}:{s['id']}"] = {**s, "days": [dt.date.fromisoformat(o["work_date"]).isoweekday()]}
    return list(picked.values())
