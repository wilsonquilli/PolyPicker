# Deploying PolyPicker (free tier)

| Piece | Host | Notes |
|---|---|---|
| Web (Next.js, `web/`) | Vercel Hobby | proxies `/api/v1/*` to the API, so browsers never call Render directly |
| API (FastAPI, `backend/`) | Render free web service (`render.yaml`) | read-only DB role; sleeps after 15 min idle, kept awake by an uptime monitor (step 6) |
| Database | Supabase free (500 MB) | ~280 MB uploaded (training-only tables stay on the Mac); growth ~12 MB/week; seasons archived automatically |
| Scheduled jobs | GitHub Actions (`.github/workflows/jobs.yml`) | public repo = unlimited minutes |

**Before every push:** `scripts/preflight.sh` (secrets check, backend tests, web lint + types + build). Render and
Vercel deploy `main` automatically. **After every deploy:** `scripts/smoke_test.sh https://<your-site>`.

Vercel Hobby is for non-commercial use. Fine for a portfolio project; once PolyPicker earns money (ads, affiliate
links, paid tier) move the web project to Vercel Pro.

Never paste passwords or connection strings into chat, code or commits. They go only into the Supabase / Render /
Vercel / GitHub dashboards, or the hidden prompts of `push_to_supabase.sh`.

## 1. Supabase
1. New project, region **East US (North Virginia)**. Save the database password in a password manager.
2. **Project Settings → Data API: turn it off.** We don't use it, and left on it can expose tables to the public anon key.
3. **Connect → Session pooler**: copy the URI (`postgresql://postgres.<ref>:[YOUR-PASSWORD]@aws-...pooler.supabase.com:5432/postgres`)
   and put your password in. Use the *session pooler*, not "direct connection" (IPv6 only; Render and GitHub can't reach it).

## 2. Copy the database (from your Mac)
```bash
cd backend && scripts/deploy/push_to_supabase.sh
```
It asks (hidden) for the pooler URI and a new password for the read-only `polypicker_api` role, then
compacts → dumps (without the rows of the training-only tables listed in `LOCAL_ONLY`: lineup possessions, FPL,
NGS, depth charts, FTN, officials) → restores → creates the role → compares row counts.

**After this first push, Supabase is the source of truth**: the jobs write forecasts and results there. The script
refuses to run again if Supabase has newer forecasts than your Mac (`FORCE=1` overrides, erasing them).

The API role's URL is the same pooler URI with the user changed: `postgresql://polypicker_api.<ref>:<api password>@aws-...pooler.supabase.com:5432/postgres`.

## 3. Render (API)
New → **Blueprint** → pick the repo (it reads `render.yaml`). When asked for the env vars:
- `API_DATABASE_URL` = the `polypicker_api.<ref>` pooler URI above
- `CORS_ORIGINS` = your Vercel URL (e.g. `https://polypicker.vercel.app`)

Check `https://<service>.onrender.com/api/v1/health` returns OK.

## 4. Vercel (web)
Import the repo, **Root Directory = `web`**, framework Next.js. Environment variable:
- `API_URL` = `https://<service>.onrender.com/api/v1`

## 5. GitHub Actions (jobs)
Repo → Settings → Secrets and variables → Actions:
- Secret `DATABASE_URL` = the `postgres.<ref>` pooler URI (owner; jobs write forecasts)
- Secret `ALERT_WEBHOOK_URL` (recommended) = e.g. `https://ntfy.sh/polypicker-<random>`: failure alerts on your phone
- Secrets `ODDS_API_KEY`, `FOOTBALL_DATA_API_KEY` if you have them
- Variable `API_PUBLIC_URL` = `https://<service>.onrender.com` (no `/api/v1`)

Then Actions → **jobs** → Run workflow → `loop` once. That starts the job loop (`polypicker loop`,
`backend/polypicker/loop.py`), which then runs around the clock:
- live scores every 3 minutes, and each game's forecasts graded within minutes of the final whistle;
- `run-all` at 11:00 and 18:00 UTC (06:00 / 13:00 ET), `refresh` every 30 min 22:00–03:30 UTC (17:00–22:30 ET);
- a ping of the API every 3 minutes, so Render never falls asleep.

Each loop lasts ~5 h and starts its successor. GitHub's own cron is not used for these: it skipped most scheduled
runs and started the rest hours late. The **watchdog** workflow checks twice an hour and restarts the loop if none
is running. What already ran is kept in the `job_runs` table, so a missed `run-all` runs late once, never twice.
To check it end to end, open the running `loop` and confirm `nba sync` succeeds (NBA.com sometimes blocks cloud
servers, see Known limits). To stop all jobs: disable both the **jobs** and **watchdog** workflows.

## 6. Uptime monitor (keeps the API awake, alerts you when it's down)
The job loop pings Render every 3 minutes, but if the loop ever stops, the free API falls asleep and the first
visitor waits ~1 minute. A free monitor (UptimeRobot, Better Stack or similar) is a second safety net and emails you:
- HTTP monitor on `https://<service>.onrender.com/api/v1/health`, every **5 minutes**, alert by email/app.
- A second one on your Vercel URL is useful too.

Always-on uses ~744 of Render's 750 free hours a month: fine for this one service, don't add a second free service.

## 7. Vercel firewall
Vercel → project → Firewall: add a rate-limit rule on `/api/v1/*` (e.g. 120 requests/minute per IP). The API has
no rate limiting of its own (see the readiness audit).

## Weekly retraining (on the Mac)
```bash
cd backend && scripts/deploy/retrain.sh          # or: scripts/deploy/retrain.sh nba
```
Catches up local data from the public sources, retrains, shows what would change, then (after you confirm) copies
only the new models to Supabase with `polypicker push-models`. Supabase's forecasts and grades are not touched; its
next `refresh`/`run-all` forecasts with the new models. The hosted jobs never train, so the Mac's `models` table is
the source of truth; `push-models` refuses to write if the two databases' models ever disagree.

The jobs load models pickled on the Mac, so GitHub and Render install the Mac's exact library versions
(`backend/constraints.txt`) on the same Python (3.14). After upgrading packages locally, regenerate it (command in
its header) and retrain.

## Backups
```bash
cd backend && scripts/deploy/backup_supabase.sh
```
Downloads the hosted database to `backend/backups/` (git-ignored, keeps the newest 8). Run it weekly, e.g. right
before retraining. Don't rely on the free plan's own backups.

## Storage upkeep (automatic)
- `polypicker compact` (end of every run-all): deletes superseded forecast revisions of finished, graded games;
  keeps the final pregame revision (what every accuracy number uses) and every revision's win-probability rows.
- `polypicker archive` (end of every run-all; no-op until a season ends): moves a finished season's player-prop
  rows to `archive/{sport}-{season}-player-predictions.parquet` (published as a GitHub release by the workflow)
  and keeps their exact accuracy sums in `archived_prediction_stats`; accuracy pages are unchanged.

## Known limits
- NBA.com sometimes blocks cloud IPs (GitHub runners). If `nba sync` fails in the Actions log, NBA results and box
  scores stop updating: tell Claude and we'll add a fallback source.
- The hosted run-all skips soccer logos (files on a GitHub runner are thrown away). When a new club appears (season
  start, cup draws) run `cd backend && .venv/bin/polypicker soccer logos` on the Mac and commit `web/public/logos` + `web/lib/soccer-logos.json`.
- Backtests and the /nba/value backtest tables are produced on the Mac and aren't pushed by `push-models`; the
  hosted copies keep the numbers from the first upload.
- Supabase pauses free projects after a week with no activity; the scheduled jobs count as activity, so keep them on.
