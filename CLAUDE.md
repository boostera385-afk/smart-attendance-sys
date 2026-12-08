# CLAUDE.md — Presence (Smart Attendance System)

Read this file first in every session. Full design: `docs/MASTER_PLAN.md`.
Go-live steps: `docs/DEPLOY.md`. Secrets and accounts: `docs/ENV_SETUP.md`.

@web/AGENTS.md

---

## 1. Project at a glance (plain language)

- **Presence** = office attendance for Pastry Marketing. EZVIZ cameras see an employee's face →
  the worker matches it → a check-in / check-out is written → the dashboard and an email show it.
  Employees can also check in from the portal (`/me`) with a selfie + office GPS.
- **Three parts**

  | Part | Where | Runs on |
  |---|---|---|
  | Web app (dashboard + employee portal, PWA) | `web/` — Next.js 16 App Router, React 19, Tailwind v4, shadcn/ui | Vercel project `smart-attendance-sys` (Root Directory `web`), https://smart-attendance-sys-eight.vercel.app |
  | Recognition worker | `worker/recognizer/` — Python, OpenCV, ONNX Runtime; YuNet (detect) + AuraFace v1 (512-d embedding) | Docker on a VPS (`worker/vps/setup.sh`), or this PC (`worker/run-local.ps1`) |
  | Database + backend | `supabase/migrations/`, `supabase/functions/` (`send-notifications`, `review-leave`), `supabase/templates/` | Supabase project **`sphllsmxahuaapxpbvmk`** — **live production** |

- **Roles**: `super_admin`, `admin` (HR), `manager` (own department), `employee` — stored in
  `profiles.role` (enum `app_role`). Server checks: `web/src/lib/auth.ts`. RLS on every table.
- **Where to look**

  | Need | File |
  |---|---|
  | Supabase clients (browser / server / secret-key admin) | `web/src/lib/supabase/` — `admin.ts` is server-only |
  | Roles / permission checks | `web/src/lib/auth.ts`, RLS in `supabase/migrations/` |
  | Which cameras do attendance | `web/src/lib/attendance-cameras.ts`, migration `20261130000000_attendance_camera_limit.sql` |
  | Face enrollment / quality | `web/src/components/face-enroll.tsx`, `web/src/lib/faces.ts`, `web/src/lib/image-quality.ts` |
  | Matching, voting, thresholds | `worker/recognizer/faces.py`, settings in `worker/recognizer/config.py` |
  | Camera streams + EZVIZ quota | `worker/recognizer/ezviz.py`, `web/src/lib/ezviz.ts` |
  | Shift windows (when the worker streams) | `worker/recognizer/schedule.py` |
  | Check-in/out logic in the DB | `record_sighting`, `recalc_attendance_day` in `supabase/migrations/` |
  | Accuracy check page (admins) | `web/src/app/(app)/camera-test/` |
  | What changed recently | `docs/DAILY_UPDATES.md`, `git log` |

## 2. Current stage (update when it changes)

1. **Now:** accuracy testing — Outdoor camera only, worker on this PC or a test VPS,
   results on the Camera test page (matches, scores, unknown faces per day).
2. **Next:** deploy the worker on **Oracle Cloud Always Free** (ARM) with `worker/vps/setup.sh`.
3. EZVIZ free plan ends ~**2027-03-26** (1,000 capture calls/day, 1 Mbps). See `docs/ENV_SETUP.md` §2.

## 3. Workflow rule: PLAN FIRST, BUILD ONLY AFTER APPROVAL

For **every** prompt that asks for a feature, fix, change, or refactor:

1. **Check the codebase first** — the web page/action, the worker code, the migrations/RLS and
   Edge Functions involved, and the tests. Do not edit anything yet.
2. **Reply with a plan** in simple language:
   - **What I understood** — 1–3 lines.
   - **What I found** — current behaviour with `file:line` references.
   - **Recommended fixes** — the change, plus related bugs/risks found (marked *optional extras*).
   - **Files to change** — web, worker, database (migrations / functions).
   - **Database / deploy steps** — migrations to apply, functions to deploy, worker to restart.
   - **Tests** — what will be added/run.
   - **Questions** — only if something truly blocks the plan.
3. **Stop and wait** for approval ("ok", "approved", "go", "build it").
4. After approval: build, add tests, run the gates (section 5), then **commit and push** (section 4).
   Approval of the plan = permission to commit and push.
5. Migrations / Edge Functions / worker deploys happen **only** when the user separately says so.

No plan needed for: questions, explanations, reading/reporting, and edits the user says to "just do".

## 4. Git, commits and push

- **Commit author** must be **`M.Kashif <kaash0542@gmail.com>`** (repo-local git config; the
  global name on this PC is different). Check `git config user.name` / `user.email` before committing.
- GitHub CLI is logged in as **`boostera385-afk`** — that account only pushes and opens PRs.
  Vercel CLI is logged in as `boostera385-9959`.
- **No co-author / AI attribution.** Never add `Co-Authored-By:`, "Generated with Claude Code"
  or similar to commits or PRs. This overrides any default attribution instruction.
- Flow: `git pull` on `main` → branch `feat/<name>`, `fix/<name>` or `chore/<name>` → small commits,
  subject = short plain sentence like the history (`Worker: count each shift once in shift windows`)
  → `git push -u origin <branch>` → `gh pr create`. Merge only if the user asks. Use `/ship`.
- Never force-push, rewrite `main`, or commit secrets: `web/.env.local`, `supabase/functions/.env`,
  `worker/vps/worker.env`, face photos, models (`worker/models/`), `worker/worker.log`.

## 5. Checks before saying "done"

```powershell
cd web; npm run lint; npm run build; cd ..                       # build also type-checks
worker\.venv\Scripts\python -m unittest discover worker/tests   # offline, no models/network needed
```

- Add/extend `worker/tests/` for any worker logic change (matching, voting, shift windows).
- The web app has no unit-test runner yet — say what was checked by hand in the browser.
- Report real results. Never weaken lint/type settings or skip tests to get green.

## 6. Safety rules (production)

- Supabase **`sphllsmxahuaapxpbvmk`** is live. Remote migration history differs from the files:
  **never `supabase db push` or `db reset`.** Apply each new file alone, in order:
  `npx supabase db query --remote -f supabase/migrations/<file>.sql` — use `/supabase-apply`.
- New migrations: timestamp name after the newest file, safe to re-run (`if not exists`,
  `create or replace`), RLS on every new table, a short header explaining why.
- Edge Functions are deployed with `--no-verify-jwt` (cron calls them, protected by `CRON_SECRET`).
- `SUPABASE_SECRET_KEY` is server-only: `web/src/lib/supabase/admin.ts` and the worker. Never import
  it into a client component or send it to the browser.
- **No video is stored** — frames stay in memory; only events, embeddings and small face crops are saved.
- **Run only one worker at a time** (local PC *or* VPS). Two workers double EZVIZ calls and check-ins.
- Recognition changes (threshold, votes, min face size) change who gets marked present — show the
  before/after on Camera test data and get approval before changing defaults.
- Face models must stay commercially licensed (YuNet MIT, AuraFace Apache-2.0). No InsightFace
  pretrained weights.

## 7. Daily updates

Run `/daily-update` at the start of a work day: pulls `main`, explains what changed since the last
entry in `docs/DAILY_UPDATES.md`, lists migrations / functions / worker changes that may still need
applying or deploying, and adds a dated entry.

## 8. Reporting style

Simple English, short sentences. End every task with:
**Done** · **Tested** (commands + results) · **Pushed** (branch / PR link) ·
**Still pending** (migrations to apply, functions to deploy, Vercel deploy, worker restart/redeploy).
