---
name: daily-update
description: Start-of-day catch-up for Presence (smart attendance). Pulls main, explains in plain language what changed since the last daily entry, flags migrations / Edge Functions / worker changes that may still need applying or deploying, and adds a dated entry to docs/DAILY_UPDATES.md.
---

# Daily update

Read-only except for `git pull` and the log file. Do not apply, deploy, or commit unless the user
asks afterwards.

1. **Sync**: `git status` (stop and report if uncommitted changes would be touched), then
   `git checkout main && git pull --ff-only`.
2. **Find the last entry**: newest `## YYYY-MM-DD` heading in `docs/DAILY_UPDATES.md`
   (or the last 7 days if there is none).
3. **Collect changes since then**:
   - `git log --since=<date> --format="%h %ad %an %s" --date=short main`
   - `gh pr list --state merged --search "merged:>=<date>" --limit 50` and `gh pr list --state open`
   - per area: `git log --since=<date> --oneline -- supabase/migrations`, `-- supabase/functions`,
     `-- worker`, `-- web`
4. **Pending work**:
   - New migration files since the last entry → "apply with `/supabase-apply`" unless the log or
     `docs/DEPLOY.md` says they were applied.
   - Changed Edge Functions → "deploy". If the CLI is linked, compare with
     `npx supabase functions list --project-ref sphllsmxahuaapxpbvmk`.
   - Changed `worker/` → "restart the local worker / re-run `bash vps/setup.sh` on the VPS".
   - Changed `web/` on `main` → Vercel deploys from GitHub; mention if a manual `vercel --prod` is needed.
5. **Write the summary** in simple English:
   - **What changed** (web app · worker · database · emails/functions · docs)
   - **Still pending** (migrations, functions, worker redeploy, Vercel)
   - **Open PRs / branches**
   - **Current stage** (from `CLAUDE.md` §2) and **next steps** (max 3)
6. **Add** it to `docs/DAILY_UPDATES.md` under `## <today YYYY-MM-DD>` (newest at top, below the
   intro). Do not commit unless the user asks.
