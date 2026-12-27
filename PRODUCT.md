# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

(Next.js site that installs as a PWA on phones: iOS Safari and Samsung Internet are explicit targets. Mobile web, not native.)

## Users

A mix, with casual fans as the largest group and a power-user layer on top:

- **Casual bettors and fans** check today's picks on their phone, usually shortly before games or while building a parlay. They want a quick answer they can trust: who's favored, by how much, and why.
- **Fans who don't bet** follow the games and use the forecasts as "who's likely to win" context.
- **Serious bettors** compare PolyPicker's probability to the price, use the value finder, line explorer and closing-line value record, and read the methodology before trusting a number.

Audience: US sports and sportsbook odds (NBA, NFL), plus Spanish-speaking soccer fans, including Ecuador's LigaPro and the South American cups.

## Product Purpose

PolyPicker turns statistical models into plain, checkable sports forecasts: win probabilities, projected scores, player stat lines, season title odds and multi-leg combos, for the NBA, NFL and 10 soccer competitions. It is both a portfolio piece (it demonstrates the data, ML and engineering behind it, and the footer links LinkedIn and GitHub) and the base for a possible business if it gets traction.

Success means a visitor understands a forecast within seconds, trusts it because the track record is public, and comes back; to an employer, the product works flawlessly and the method holds up to scrutiny.

## Positioning

It looks like a prediction market (Polymarket-style browsing), but nothing is traded: every percentage comes from PolyPicker's own models, and each one is graded against what actually happened. NBA forecasts combine the betting market with injury and lineup data (player ratings, the official injury report, confirmed lineups), and fall back to the model alone when no line is posted. A neighboring tips site can't truthfully copy the public, graded accuracy record, the closing-line-value tracking, or equal coverage in English and Spanish, including Ecuadorian and South American soccer.

## Operating Context

- Used mostly on phones, often next to a sportsbook app. Visitors cross-check prices with the books and with Polymarket or Kalshi.
- Forecasts refresh through the day (morning and early-afternoon runs, plus pre-game refreshes); visitors expect "updated X ago" freshness and live scores on game days.
- The combo grader keeps the combo being built in the browser (localStorage) only. PolyPicker does not track or store the bets people place; a "My bets" tracker existed and was removed on 2026-12-27 because bet tracking leads toward saved histories and accounts.
- Read-only public API behind the site; no wagering happens on PolyPicker.

## Capabilities and Constraints

- Sports: NBA, NFL, soccer (Premier League, LaLiga, Bundesliga, Serie A, Ligue 1, Champions League, Europa League, Copa Libertadores, Copa Sudamericana, Ecuador LigaPro).
- Features: game forecasts with reasons ("why we pick"), line explorer and custom lines, player props (NBA), value finder with EV and closing-line value (NBA), suggested combos (3/4/5 legs, safer/riskier), a combo grader (A–F), season futures, line movement, standings, team and player pages, per-sport accuracy pages, methodology, global search, and EN/ES switching.
- **Firm rules (confirmed):**
  - **Honest about accuracy:** always show the real track record, misses included. Never hype picks or promise wins.
  - **Responsible gambling:** keep the 21+, "informational only, not financial advice" and problem-gambling (1-800-GAMBLER) messaging. Never pressure anyone to bet.
  - **Spanish equals English:** every feature and string ships in both languages at the same time.
  - **Free, no accounts:** no sign-up, login or paywall. Everything is readable anonymously and personal data stays in the browser.
- Undecided: how a future business would earn money (ads, a premium tier, affiliate links). Any of these must still respect the four firm rules.
- Terminology: "combo" (the site's word for a parlay), "leg", "value bet", "edge", "EV", "closing-line value (CLV)", "forecast" (not "lock" or "guarantee").

## Brand Commitments

- Name: **PolyPicker**. Logo: `web/public/brand/logo-dark.png`, `web/public/brand/logo-light.png` (source: `web/design/PolyPickerLogo.png`), a blue chart-mark wordmark.
- Original branding. The Polymarket resemblance is interaction-level only.
- Official team logos are used (chosen deliberately). Soccer club crests come from ESPN's logo CDN.
- Voice, from the existing copy: plain, explanatory, candid about uncertainty and losses ("Most bettors lose over time; even positive-EV bets lose often."). It says "our model" and shows the reasoning rather than selling.

## Evidence on Hand

- Live, graded accuracy per sport on the site's accuracy pages, computed from the database. Quote those pages rather than hardcoding figures, because the numbers change daily.
- Historical backtests are documented in the backend (`backend/README.md`, `docs/quant-audit-2026-12-21.md`).
- No testimonials, user counts, press or revenue exist. Don't invent any.

## Product Principles

1. **Show the work.** Every number is traceable to a method, a freshness time and a graded record.
2. **Trust over excitement.** Candor about uncertainty beats hype; a miss is shown as plainly as a hit.
3. **Fast answer, deep option.** A casual fan gets the pick in seconds; a serious bettor can drill into EV, CLV and calibration without leaving.
4. **One product in two languages.** Spanish speakers get the same depth, coverage and polish as English speakers.
5. **Free and private by default.** No accounts or paywalls, and no tracking of the bets people place.

## Accessibility & Inclusion

- WCAG AA contrast (4.5:1 for body text) in both light and dark themes. Verified for the current palette on 2026-12-27.
- Full bilingual parity (EN/ES).
- Phone-first: touch targets, safe-area insets and installable PWA behavior.
