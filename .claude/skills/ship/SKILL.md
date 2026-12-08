---
name: ship
description: Commit and push approved Presence (smart attendance) work with the correct author (M.Kashif <kaash0542@gmail.com>), no co-author/AI attribution, on a feature branch, and open a PR. Use after the user approved the plan and the build is done.
---

# Ship (commit + push + PR)

Only after the user approved the plan (CLAUDE.md §3).

1. **Identity check** — must print `M.Kashif` and `kaash0542@gmail.com`:
   `git config user.name; git config user.email`
   If not: `git config user.name "M.Kashif"` and `git config user.email "kaash0542@gmail.com"`
   (repo-local — the global name on this PC is different).
2. **Gates** (report real results, never fake green):
   `cd web && npm run lint && npm run build`, then from the repo root
   `worker/.venv/Scripts/python -m unittest discover worker/tests`.
   Skip a gate only if that part was not touched, and say so.
3. **Branch** — if on `main`, create `feat/<name>` / `fix/<name>` / `chore/<name>`.
4. **Stage only the task's files** (`git add <paths>`, never blindly `git add -A`). Never stage
   `.env*` (except `.env.example`), `worker/vps/worker.env`, `worker/models/`, `worker/worker.log`,
   face photos or probe output. Review `git diff --cached --stat`.
5. **Commit** — one plain subject like the history (`Worker: ...`, `Leaves: ...`, `Docs: ...`).
   **No `Co-Authored-By`, no "Generated with Claude Code", no AI attribution.**
6. **Push**: `git push -u origin <branch>` (gh is logged in as `boostera385-afk`).
7. **PR**: `gh pr create --base main --title "<subject>" --body "<summary>"` with sections:
   What changed · Tests run · Still pending (migrations / functions / worker redeploy / Vercel).
   No attribution footer.
8. Verify: `git log -1 --format="%an <%ae>%n%b"` shows `M.Kashif <kaash0542@gmail.com>` and no
   trailer. Report the PR link.
