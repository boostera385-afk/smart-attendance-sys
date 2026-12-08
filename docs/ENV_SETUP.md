# Environment setup — where to get every secret

Two secret files (both **git-ignored**, never committed):

| File | Used by | Fill in |
|---|---|---|
| `web/.env.local` | Next.js app (local) + copied to Vercel | Supabase, EZVIZ, app URL |
| `supabase/functions/.env` | Supabase Edge Functions (emails, AI review) | Resend, mail sender, app URL, cron secret |

The **OpenAI key is not in any file** — an admin pastes it in the app: **Settings › AI leave review**.

---

## 1. Supabase (database, login, storage)

1. Go to **supabase.com** → sign in → **New project**.
   Name `smart-attendance`, choose a strong DB password (save it), region closest to the office
   (e.g. *Singapore* or *Mumbai* for Pakistan).
2. When ready: **Project Settings › API Keys** (or the **Connect** button):
   - **Project URL** → `NEXT_PUBLIC_SUPABASE_URL`
   - **Publishable key** (`sb_publishable_…`) → `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`
   - **Secret key** (`sb_secret_…`, click *Reveal*) → `SUPABASE_SECRET_KEY` — server only, never share.
3. Apply the database (from the project folder). **Only for a brand-new, empty project:**
   ```powershell
   npx supabase login
   npx supabase link --project-ref <project-ref>      # the abcdefgh part of the URL
   npx supabase db push                               # runs supabase/migrations/*
   ```
   ⚠ The live project (`sphllsmxahuaapxpbvmk`) has a different migration history — **never `db push` or
   `db reset` there**. Apply each new file on its own as shown in `docs/DEPLOY.md` §1.
4. **Vault secrets** for scheduled jobs: Dashboard › **Project Settings › Vault** › *Add new secret*:
   - `project_url` = your Project URL
   - `cron_secret` = the same value as `CRON_SECRET` (step 4 below)
5. **Auth**: Authentication › Sign In / Providers › turn **off** "Allow new users to sign up" (invite-only).

## 2. EZVIZ cameras

1. Go to **https://isgpopen.ezviz.com/console/login.html** (Asia/Singapore region, for Pakistan accounts; open.ezvizlife.com sign-in is broken) → sign in with the **same EZVIZ account used in EZVIZ Studio**.
2. Developer / **My Application** → *Create application* → copy **AppKey** and **AppSecret**.
   - `EZVIZ_APP_KEY`, `EZVIZ_APP_SECRET`
3. Test the cameras:
   ```powershell
   $env:EZVIZ_APP_KEY="..."; $env:EZVIZ_APP_SECRET="..."
   python worker/ezviz_probe.py
   ```

### EZVIZ developer links (checked 2026-11-26)

| What | Link | Status |
|---|---|---|
| **Developer console login (use this)** | https://isgpopen.ezviz.com/console/login.html → *By email* | ✅ works (our account is in the Singapore region) |
| Console home / My Application | https://isgpopen.ezviz.com/console/home.html | ✅ after login |
| API domain (set automatically from the token) | https://isgpopen.ezvizlife.com | ✅ token + 10 devices OK |
| API docs (English) | https://open.ys7.com/help/en | ✅ |
| Other regions, only if an account isn't found | India https://iindiaopen.ezviz.com/console/login.html · Europe https://ieuopen.ezviz.com/console/login.html | ✅ |
| `open.ezvizlife.com` › *Sign in* / `/console/*` | — | ❌ 404 |
| `open.ezvizlife.com/login` | — | ❌ OAuth page for other apps, shows error 10017 |
| ezvizstore.pk | — | ❌ shop only, no developer keys |

First login asks for a one-time developer profile: Business · Pastry Marketing · Pakistan · application **Presence**, type *Website address* = `https://smart-attendance-sys-eight.vercel.app`.

**Probe result (2026-11-26):** all 10 cameras online, snapshots OK (768×432, too small for recognition at distance).
Live stream fails with **60019 "Encryption is enabled"** → in the EZVIZ app: camera › ⚙ Settings › **Video Encryption: off** (at least the entrance/exit cameras),
or keep it on and supply each camera's 6-letter verification code (from its sticker) to the worker.

### EZVIZ quota & free period — how to check (added 2026-11-30)

| What | Link |
|---|---|
| Sign in (Singapore region) | https://isgpopen.ezviz.com/console/login.html → *By email* |
| Console home → *My Application* → your app (**Presence**) → usage / package / expiry | https://isgpopen.ezviz.com/console/home.html |
| Published plans & limits | https://isaopen.ezviz.com/price |
| Custom package / quota questions | open-team@ezvizlife.com |

Published free plan: **10 devices, 1 Mbps, 10,000 general calls/day, 1,000 snapshot (capture) calls/day,
20 calls/min/device, free for 120 days** from developer sign-up (ours: ~2026-11-26 → ends ~**2027-03-26**,
confirm in the console). After that live video needs the paid E1 plan (599.99 USD/year).

Check in the console: today's call count, the daily limit actually applied to our app (on 2026-11-30 the
live-address call was refused with **10007 "Call times reach the upper-limit: 1000"**), and the package end date.

Worker budget (env, per UTC day): `EZVIZ_DAILY_BUDGET=9000`, `EZVIZ_CAPTURE_BUDGET=500`. In stream mode
the worker needs ~100–200 calls/day for 2 cameras; only snapshot fallback can burn the quota.

## 3. Resend (sending emails)

1. **resend.com** → sign up → **API Keys** › *Create API key* (permission: Sending) → `RESEND_API_KEY` (`re_…`).
2. **Domains** › *Add domain* (e.g. `yourcompany.com`) → add the DNS records it shows → wait for *Verified*.
3. `MAIL_FROM` = `Presence <attendance@yourcompany.com>`.
   Before the domain is verified you can test with `Presence <onboarding@resend.dev>` (sends only to your own Resend email).
4. **Invite email** (after the domain is verified): Supabase › Authentication › Emails › SMTP settings › enable custom SMTP:
   host `smtp.resend.com`, port `465`, user `resend`, password = Resend API key, sender = the `MAIL_FROM` address, name `Presence`.
   Then Templates › *Invite user*: subject `Your Presence account invitation from Pastry Marketing`, body = `supabase/templates/invite.html`.
   The free plan doesn't allow template edits without custom SMTP.

## 4. Cron secret

Any long random string. Generate:
```powershell
node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"
```
Put it in `supabase/functions/.env` as `CRON_SECRET` **and** in Supabase Vault as `cron_secret`.

## 5. Upload Edge Function secrets & deploy functions

```powershell
npx supabase secrets set --env-file supabase/functions/.env
npx supabase functions deploy send-notifications --no-verify-jwt
npx supabase functions deploy review-leave --no-verify-jwt
```
(`--no-verify-jwt` because they are called by cron and protected by `CRON_SECRET` instead.)

## 6. OpenAI (AI leave review) — in the app, not a file

1. **platform.openai.com** → *API keys* › *Create new secret key* (`sk-…`).
2. **Settings › Limits**: set a monthly budget (e.g. $10 — leave reviews cost fractions of a cent each).
3. In Presence: **Settings › AI leave review** → paste key → *Verify & save* → turn AI review on.

## 7. Vercel (hosting) — CLI is logged in as `boostera385-9959`

Recommended: import from GitHub so every push deploys automatically.

1. **vercel.com/new** → *Import* `boostera385-afk/smart-attendance-sys`.
2. **Root Directory: `web`** (important) · Framework: Next.js (auto).
3. Environment Variables: add the values from `web/.env.local`
   (set `NEXT_PUBLIC_APP_URL` to the Vercel URL). Deploy.

Or with the CLI — from the **repo root** (the project's Root Directory setting is already `web`, so
running from `web/` would look for `web/web`):
```powershell
vercel link                                  # create/link the project (Root Directory = web)
# push every filled line of web/.env.local to Production:
Get-Content web\.env.local | Where-Object { $_ -match '^[A-Z_]+=.+' } | ForEach-Object {
  $k, $v = $_ -split '=', 2; $v | vercel env add $k production
}
vercel --prod
```

After deploying, put the Vercel URL into `APP_URL` (functions `.env`) and re-run step 5's `secrets set`.

## Checklist

- [ ] Supabase URL + publishable + secret key → `web/.env.local`
- [ ] Migrations pushed, Vault `project_url` + `cron_secret`, sign-ups disabled
- [ ] EZVIZ AppKey/Secret → `web/.env.local`, probe script run
- [ ] Resend key + verified domain → `supabase/functions/.env`
- [ ] `CRON_SECRET` in functions `.env` and Vault
- [ ] Function secrets uploaded, functions deployed
- [ ] Vercel project (root `web`) with env vars, deployed
- [ ] OpenAI key saved in Settings › AI leave review
