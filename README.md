<p align="center">
  <img src="docs/readme/logo.png" alt="PolyPicker logo" width="120">
</p>

<h1 align="center">PolyPicker</h1>

<p align="center"><strong>Free, honest sports forecasts for the NBA, NFL and 10 soccer competitions</strong></p>

<p align="center">
  <a href="https://poly-picker.vercel.app"><strong>poly-picker.vercel.app</strong></a> ·
  English &amp; Español · No accounts · Installs on iPhone and Android
</p>

<p align="center">
  <img src="docs/readme/demo.gif" alt="Scrolling the PolyPicker home page on a phone: a live game, games that just finished with their picks graded, combos and championship odds" width="320">
</p>

Before a game, you're usually juggling a sportsbook, Polymarket or Kalshi, and a pile of tips from people who never show their track record. Who's actually favored, by how much, and why?

**PolyPicker** gives every game a clear win probability from machine-learning models trained on years of game data, shown next to what the betting markets say. Every pick is graded in public once the game ends, so you can see how often the model has been right before you trust it.

**The goal:** help people make smarter, better-informed picks on apps like Polymarket, with a transparent forecast next to the market's price and an honest record of how often our forecasts turn out right.

## Light & Dark

| Light | Dark |
|---|---|
| ![The PolyPicker home page in light mode: a live NBA game, games that just finished marked "Pick right" or "Pick wrong", and the combo grader](docs/readme/home-desktop.png) | ![The same home page in dark mode](docs/readme/home-desktop-dark.png) |

## On your phone

| Home | Game forecast | En español |
|---|---|---|
| ![Phone home page with the live game and just-finished results](docs/readme/mobile-home.png) | ![Phone game page: Spurs 83% to win, with the projected margin chart](docs/readme/mobile-game.png) | ![The home page in Spanish: "En vivo ahora", "Recién terminados"](docs/readme/mobile-es.png) |

## Features

- **Win probabilities for every game:** NBA, NFL and 10 soccer competitions, with projected scores, spreads, totals and player stat lines.
- **Side by side with the market:** each forecast is shown next to sportsbook odds and Polymarket / Kalshi prices, and says when they agree or differ.
- **Plain-language reasons:** short explanations like "Magic will be without Franz Wagner" or "no wins in the last 5".
- **Live scores:** updated every few minutes during games, with results and "Pick right / Pick wrong" shown minutes after the final whistle.
- **Combo grader:** tap outcomes across sports to build a multi-leg combo, and get its chance to hit, fair odds and how it compares to the market.
- **Who wins it all?:** season simulations for championship odds in every league.
- **A public accuracy record:** every forecast is graded and compared to sportsbooks, Polymarket and simple baselines.
- **English and Spanish, equally:** every page, label and explanation, including Ecuador's LigaPro and the South American cups.
- **Free, no accounts:** no sign-up, no tracking of your bets. Your combo stays in your own browser.

## Grade your combo

<p align="center">
  <img src="docs/readme/combo.gif" alt="Tapping Pistons, Raptors and 76ers to win, then the grader shows grade B, 44% chance to hit, fair odds +126, in line with the market" width="320">
</p>

Tap any outcome on a game card to add it as a leg, one per game, across any sports. The grader returns a letter grade, the chance every leg hits (our leg probabilities multiplied together), the fair odds, an estimated payout, and whether the betting market is more or less optimistic than our models. It also flags the **weakest leg**, so you know what's dragging the combo down.

## English & Español

<p align="center">
  <img src="docs/readme/language.gif" alt="The same page switching between English and Spanish" width="320">
</p>

Spanish isn't a translation afterthought. Every page, button, explanation and error message exists in both languages, and switching keeps you on the same page.

## Coverage

| Sport | Competitions |
|---|---|
| 🏀 Basketball | NBA |
| 🏈 Football | NFL |
| ⚽ Soccer | Premier League, LaLiga, Bundesliga, Serie A, Ligue 1, Champions League, Europa League, Copa Libertadores, Copa Sudamericana, Ecuador LigaPro |

## Honest about accuracy

<p align="center">
  <img src="docs/readme/accuracy-desktop.png" alt="NBA accuracy page: picked the winner in 182 of 258 games (70.5%), the same as the sportsbooks (70.5%) and Polymarket (70.2%), well ahead of always picking the home team (51.9%)" width="900">
</p>

No model beats the betting market every day, and PolyPicker doesn't pretend to. The accuracy pages show exactly how the forecasts have done: how many winners they picked, how well the percentages matched reality, and how that compares to sportsbook closing lines, Polymarket and simple baselines like "always pick the home team". In backtests the models pick about as many winners as the sportsbooks, not more, and the site says so.

See the live numbers: [NBA](https://poly-picker.vercel.app/nba/accuracy) · [NFL](https://poly-picker.vercel.app/nfl/accuracy) · [Premier League](https://poly-picker.vercel.app/soccer/epl/accuracy)

## Install the app

PolyPicker is a web app you can install from the browser. There's no App Store download.

- **iPhone (Safari):** open [poly-picker.vercel.app](https://poly-picker.vercel.app), tap **Share**, then **Add to Home Screen**.
- **Android (Chrome or Samsung Internet):** open the site and tap **Install** in the banner or the browser menu.

It opens full screen like a native app, with its own icon, and keeps a copy of pages you've visited for when you're offline.

## How it works

```
 Data sources                Models & jobs (Python)              Site
 ────────────                ──────────────────────              ────
 NBA.com, ESPN, nflverse ─┐
 Odds, Polymarket, Kalshi ├─► ETL ─► feature building ─► scikit-learn models ─► PostgreSQL ─► FastAPI ─► Next.js
 Injury reports, weather ─┘                                  ▲                  (Supabase)   (Render)   (Vercel)
                                          job loop on GitHub Actions:
                                          live scores every 3 min, grading as games end,
                                          full update twice a day, pre-game refreshes
```

1. **Data:** schedules, box scores, injuries, confirmed lineups, betting lines and prediction-market prices are collected for every league.
2. **Models:** each sport has its own models, trained in time order so they only ever learn from games that had already happened. The NBA model combines the betting market with player ratings and injury and lineup news.
3. **Forecasts:** published before each game and never edited afterwards; a database trigger blocks changes. New information creates a new revision instead, so the record can't be rewritten after the fact.
4. **Grading:** when a game ends, its forecasts are graded automatically, and the accuracy pages update.
5. **Always up to date:** a job loop on GitHub Actions syncs live scores every 3 minutes, runs the full update twice a day, and keeps the API awake. Each run starts its own successor, and a watchdog workflow restarts the chain if it ever stops.

## Technology Stack

| Layer | Technology | Used for |
|---|---|---|
| Models & data | **Python 3.14**, scikit-learn, NumPy, SciPy, Polars | Data collection, feature building, training, forecasting and grading |
| API | **FastAPI**, SQLAlchemy | A read-only public API behind the site |
| Database | **PostgreSQL 17** (Supabase) | Games, forecasts with full revision history, accuracy records |
| Website | **TypeScript**, **Next.js 16** (React, Cache Components), Tailwind CSS | Server-rendered pages that stream live data |
| App | Progressive Web App (service worker, web manifest) | Installable on iPhone and Android, offline copies of visited pages |
| Hosting | **Vercel** (site), **Render** (API), **Supabase** (database) | All in the same US-East region for speed |
| Automation | **GitHub Actions** | The always-on job loop, watchdog and season archives |
| Testing | pytest, ESLint, TypeScript | 250+ backend tests, lint and type checks, a pre-push check and a post-deploy smoke test |

**How the pieces fit:**

- `backend/polypicker/` holds the data pipelines, models, grading and the FastAPI app (`api/`), plus the job loop (`loop.py`).
- `web/` is the Next.js site: `app/[lang]/` serves every page in English and Spanish, and `lib/i18n/` holds the translations.
- `.github/workflows/` runs the job loop (`jobs.yml`) and its watchdog (`watchdog.yml`).
- `docs/DEPLOY.md` walks through hosting it yourself, step by step.

## Run it locally

You'll need Docker, Python 3.14 and Node.js.

```bash
# Backend: database, data, models, API
cd backend
docker compose up -d --wait                         # PostgreSQL on localhost:5433
python3.14 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/polypicker db init
# first time only: load history and train the models (full steps per league in backend/README.md)
.venv/bin/polypicker run-all                        # collect today's data and publish forecasts for every league
.venv/bin/uvicorn polypicker.api.main:app --port 8000

# Website (in a second terminal)
cd web
cp .env.example .env.local
npm install && npm run dev                          # http://localhost:3000
```

The first run needs historical data and trained models: [backend/README.md](backend/README.md) covers that, plus every command and data source, and [docs/DEPLOY.md](docs/DEPLOY.md) for hosting.

## Responsible gambling

PolyPicker offers forecasts, not guarantees, and no wagering happens on the site. Even a well-calibrated 80% favorite loses one time in five. Only bet what you can afford to lose. If gambling stops being fun, help is available: in the US, call or text **1-800-GAMBLER**.

## Feedback & Support

Found a bug, have an idea, or want another league covered? Feedback is welcome.

**Contact:** [wilo240105@gmail.com](mailto:wilo240105@gmail.com) · [LinkedIn](https://www.linkedin.com/in/wilson-quilli-8469b4291/) · [GitHub](https://github.com/wilsonquilli)

---

*PolyPicker is an independent project. It is not affiliated with, endorsed by, or officially associated with Polymarket, Kalshi, the NBA, the NFL, or any league, team or sportsbook. Team names and logos belong to their owners.*
