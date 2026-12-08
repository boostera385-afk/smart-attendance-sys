# Go-live checklist

Three parts: **database** (Supabase), **web app** (Vercel project `smart-attendance-sys`, root `web/`),
**recognition worker** (Docker on a VPS — Google Cloud / OVHcloud now, Oracle Always Free later — or this PC).

## 1. Database migration

New in `supabase/migrations/20261127000000_enrollment_recognition.sql`: face photo uploads, camera
sightings → check-in/out (`record_sighting`), auto check-out + absent marking every 15 min, a private
`documents` bucket, and a `channel` column on notifications (email now; WhatsApp/Slack later).

The remote migration history has different version numbers from the files (the earlier ones were applied
by another tool), so **never run `supabase db push` or `db reset`** — apply each new file directly:

```powershell
cd "C:\Users\Kashif\Documents\Kashif\Face Attendance System\smart-attendance-sys"
npx supabase link --project-ref sphllsmxahuaapxpbvmk
npx supabase db query --remote -f supabase/migrations/20261127000000_enrollment_recognition.sql
```

Then redeploy the email function (it now sends only `channel = email` rows):

```powershell
npx supabase functions deploy send-notifications
```

### Portal attendance (2026-11-28)

Self check-in/out from `/me` with selfie + office GPS, admin-selectable mode (Settings → Attendance), camera
test mode, missing check-out flag. Apply both files **in order** (the enum value must commit first):

```powershell
npx supabase db query --remote -f supabase/migrations/20261128000000_web_source.sql
npx supabase db query --remote -f supabase/migrations/20261128000100_portal_attendance.sql
npx supabase functions deploy send-notifications
```

Then in the app: Settings → Attendance → set the office location (stand in the office, "Use my location",
Save). Mode defaults to **Portal only** with selfie + GPS required. Redeploy the worker so it keeps
test-mode snapshots.

## 2. Web app (Vercel)

Environment variables (Production): `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`,
`SUPABASE_SECRET_KEY`, `EZVIZ_APP_KEY`, `EZVIZ_APP_SECRET`,
`NEXT_PUBLIC_APP_URL=https://smart-attendance-sys-eight.vercel.app`.

Supabase › Authentication › URL configuration: Site URL = the app URL; Redirect URLs include
`https://smart-attendance-sys-eight.vercel.app/auth/callback`. Invite emails link there.

```powershell
cd web
npm run build        # must pass
cd ..                # deploy from the repo root (the Vercel project's root directory is already web)
vercel --prod
```

## 3. Recognition worker

The worker reads the cameras (HLS stream, EZVIZ snapshots as fallback), matches faces and writes
attendance. Models: YuNet (MIT) + AuraFace v1 (Apache-2.0), downloaded at image build.

The Vercel Daemon was removed on 2026-11-30 (Hobby allowance ~10 vCPU-h/month, and it shared the EZVIZ
1000-calls/day quota). **Run only one worker at a time** — two workers double the EZVIZ calls and the
check-ins.

**VPS (Google Cloud / OVHcloud now, Oracle Always Free later)** — any Ubuntu server:

```bash
# upload the worker/ folder, then on the server, inside it:
cp vps/worker.env.example vps/worker.env    # fill in the keys (never commit this file)
bash vps/setup.sh                           # installs Docker, builds, starts; re-run after new code
```

**This Windows PC (testing)** — no Docker, stops when the window closes; reads `web/.env.local`:

```powershell
cd worker
python -m venv .venv
.venv\Scripts\python -m pip install numpy opencv-python-headless onnxruntime httpx
.venv\Scripts\python download_models.py
.\run-local.ps1                             # log: worker\worker.log
```

**Any other Docker host:**

```powershell
docker build -t presence-worker worker
docker run -d --restart unless-stopped --env-file web/.env.local presence-worker
```

Optional tuning env vars (defaults from `worker/recognizer/config.py`): `MATCH_THRESHOLD` (0.42),
`MATCH_MARGIN` (0.05), `MATCH_VOTES` (2), `VOTE_WINDOW_SECONDS` (20), `MIN_FACE_PX` (60),
`SIGHTING_INTERVAL_SECONDS` (60), `SNAPSHOT_INTERVAL_SECONDS` (30), `MOTION_THRESHOLD` (4),
`STREAM_WINDOWS` (on), `WINDOW_MARGINS` (60,120,30,180 — minutes before/after shift start, before/after
shift end), `WORK_TIMEZONE` (Asia/Karachi), `EZVIZ_DAILY_BUDGET` (9000), `EZVIZ_CAPTURE_BUDGET` (500).
A camera's own threshold (Cameras page) wins.

## 4. First run

1. **Cameras** › *Import from EZVIZ* → set **Outdoor** to *Check-in & out* (any camera can be switched later).
   Video encryption must be off on every camera used (EZVIZ app › camera › Settings).
2. **Departments** › check names. **Shifts** › add holidays.
3. **Employees** › *Add employee* → profile, hours, salary → invite email.
4. Employee opens the invite, sets a password, **My attendance** › *Take photos* (5 angles).
5. HR › employee › *Approve faces*. The employee is **Active** and the worker picks the faces up within a minute.
6. Walk past the camera: check-in appears on the dashboard live feed and a receipt email is sent.

## Known limits

- Recognition needs faces ≥ ~60 px wide in the camera image. The current Outdoor view is wide; move it
  closer or zoom for reliable matches.
- No liveness model yet: 2 agreeing frames are required, but a printed photo could fool it.
- Camera voice greeting: the EZVIZ voice API is unverified, so the switch is stored but not used yet.
- WhatsApp (HR / leave) and Slack (reports) are planned; the notifications table already has a `channel` column.
