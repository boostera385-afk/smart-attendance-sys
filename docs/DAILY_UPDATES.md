# Daily updates

Plain-language log of what changed and what is still pending. Newest first.
Written by `/daily-update` (see `.claude/skills/daily-update/SKILL.md`).

## 2026-12-08

**What changed**
- Claude setup: `CLAUDE.md` (project map, plan-first rule, git credit, safety rules), `.claude/settings.json`,
  skills `/daily-update`, `/ship`, `/supabase-apply`.
- Docs brought up to date: the worker runs on a VPS or this PC (the Vercel Daemon was removed 2026-11-30); never
  `db push` on the live project; Vercel CLI runs from the repo root; full list of worker tuning settings.
- Earlier today: Supabase invite email template and setup steps (`9bf034f`).

**Still pending**
- Supabase › Auth › Templates › *Invite user* uses `supabase/templates/invite.html` once custom SMTP is on
  (`docs/ENV_SETUP.md` §3.4).

**Current stage:** accuracy testing with the Outdoor camera → then deploy the worker on Oracle Cloud Always Free.

**Next steps**
1. Fill `web/.env.local`, run the worker locally (`worker\run-local.ps1`), enroll test faces.
2. Collect matches / scores / unknown faces on the Camera test page for a few days.
3. Tune `MATCH_THRESHOLD` / `MIN_FACE_PX` from the results, then set up the Oracle VPS.
