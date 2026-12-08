---
name: supabase-apply
description: Apply approved Presence migrations and deploy Edge Functions to Supabase project sphllsmxahuaapxpbvmk via the CLI. Use ONLY when the user explicitly says to apply/deploy in this session.
---

# Apply migrations / deploy Edge Functions

Target: **`sphllsmxahuaapxpbvmk`** — live production. Confirm the exact list of files / functions
with the user before running anything.

## 0. Setup (once per machine)
- `npx supabase login` is interactive — ask the user to run `! npx supabase login`.
- `npx supabase link --project-ref sphllsmxahuaapxpbvmk` (from the repo root).

## 1. Migrations
**Never** `db push` or `db reset` — the remote history has different version numbers from the files.

For each approved file, **in timestamp order** (an enum value must be committed before a file that
uses it — see `docs/DEPLOY.md` "Portal attendance"):
1. Read the file. Check it is safe to re-run (`if not exists`, `create or replace`) and that new tables
   have RLS enabled + policies.
2. Apply exactly as written:
   `npx supabase db query --remote -f supabase/migrations/<file>.sql`
3. Verify with a read-only query (`pg_proc`, `pg_policy`, `information_schema.columns`) that the
   objects exist.
Stop at the first failure and report; do not improvise fixes on production.

## 2. Edge Functions
`npx supabase functions deploy <name> --no-verify-jwt --project-ref sphllsmxahuaapxpbvmk`
(`send-notifications`, `review-leave` — called by cron, protected by `CRON_SECRET`.)
- New secrets: ask the user to add them to `supabase/functions/.env` and run
  `npx supabase secrets set --env-file supabase/functions/.env`; never print values.
- Verify: `npx supabase functions list --project-ref sphllsmxahuaapxpbvmk` (new version, ACTIVE).

## 3. Record it
Add to `docs/DAILY_UPDATES.md` (and the matching section of `docs/DEPLOY.md` for go-live steps):
`<date>: applied <files>; deployed <functions> (vN)`.
Remind the user what is still separate: worker restart / VPS `bash vps/setup.sh`, Vercel deploy,
any in-app setting (e.g. Settings › Attendance).
