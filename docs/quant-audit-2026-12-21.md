# Quantitative pricing audit — 2026-12-21

Scope: PolyPicker's odds handling, margin removal, value finder, CLV, combos/grader, backtests and
statistics, checked against the methods in *The Quantitative Edge in Sports Pricing*. Every formula was
re-derived independently and is covered by tests (`tests/test_pricing.py`, `tests/test_stats_edge.py`). Each change
was kept only if it improved correctness or held up in an out-of-sample (chronological) test.

## 1. Audit by methodology

Status = state **before** this pass → what was done.

| Area | Method | Before | Action |
|---|---|---|---|
| Odds | American ↔ decimal ↔ probability | Implemented ×3 (copies in `ml/value.py`, `espn_odds.py`, `grader.py`); accepted −100 < a < +100 | Single `polypicker/pricing.py`, others delegate; invalid American odds → None |
| Odds | Prediction-market price as odds | **Incorrect**: Polymarket outcome price (last trade / mid) used as buyable at 1/p, no spread, no fee | Ask + taker fee: `d = 1 / (a (1 + r (1 − a)))` (Polymarket docs: fee = C·r·p·(1−p), sports r = 0.05); books wider than 5¢ skipped |
| Odds | q = 1/d break-even | Implemented | — |
| Margin | S = Σq, overround S − 1 | Implemented implicitly (soccer overround filters) | `overround()`; also `margin() = 1 − 1/S`. Note: the reference calls S − 1 the "margin"; that is the overround. The book's hold is 1 − 1/S (S = 1.05 → 5.0% vs 4.76%) |
| De-vig | Proportional q/S | Implemented | Kept as default (evidence below) |
| De-vig | Power, Shin (+ additive, odds-ratio) | Missing | Implemented for n-way markets and evaluated (`devig-eval`); **not adopted** |
| EV | EV = p·d − 1 | Implemented, generalised for pushes (p·d − 1 + P(push)) | — (the reference formula ignores pushes) |
| EV | Edge p − 1/d | Missing (combos used p_model − p_no-vig, a different quantity) | `probability_edge()`; EV = d × edge |
| Markets | Two-way and multi-outcome | Implemented (soccer 1X2) | — |
| Edge validation | Model-vs-market disagreement ≠ profit | **Missing**: any EV ≥ 3% at the raw (or fixed-blend) probability was a pick | Edge shrinkage β (`polypicker/edge.py`), fitted chronologically |
| Edge validation | Uncertainty / estimation error | Missing | β with game-clustered s.e.; ROI/CLV bootstrap CIs |
| Edge validation | "No edge" classification | Missing | Labels `value` / `marginal` / `no_edge` / `insufficient` on every candidate and pick |
| Arbitrage | A = Σ1/d < 1, return 1/A − 1 | Missing | `arbitrage()` + research scan; **not shipped** (see §3) |
| Arbitrage | Stale odds, limits, movement | Partial (EV cap 40%, soccer "moved off close" filter) | Value list now shows only picks re-confirmed by the latest run; limits: not applicable (no limit data, none invented) |
| Lines | Opening / current / closing | Implemented (NBA books + props, NFL ESPN, soccer fdcuk + Odds API snapshots) | — |
| Lines | Movement analysis, reference markets | Implemented (`api/linemove.py`; Pinnacle feeds NBA model) | — |
| Lines | Lagging-book detection | Missing | Not built: needs simultaneous multi-book snapshots (only 47 NFL / 62 soccer markets exist) |
| Lines | Middles | Missing | `middle()` only: per-book spread/total *prices* aren't stored, so middles can't be evaluated honestly |
| Lines | Causes of movement | Descriptive only | Unchanged (no causal claims made) |
| Parlays | Compounded margin 1 − Π(pᵢdᵢ) | **Missing and payouts overstated**: combos/grader paid out at margin-free prices | `parlay_margin()`; payouts now use real book prices when every leg has one (`payout_basis: "book"`), grader adds `book_payout`, `compounded_margin` |
| Parlays | Correlated legs | Implemented by construction (one leg per game) | `parlay_margin_joint()` for when a joint probability exists |
| CLV | Probability shift p_close − p_entry | Implemented (`clv_prob`) | — |
| CLV | Price ratio d_entry/d_close − 1 | Missing | `clv_price` (books, same line); backfilled 61 graded picks |
| CLV | Timestamped predictions | Implemented (immutable revisions, `flagged_at`) | — |
| Statistics | Significance of ROI / CLV | Missing (raw ROI only) | Cluster-bootstrap CI + one-sided p, exact binomial beat-close test, required sample size |
| Statistics | Multiple testing | Missing | Benjamini–Hochberg across rules / buckets |
| Statistics | Out-of-sample validation | Implemented for models; **look-ahead in the props value rule** (30% blend weight chosen on the same 2026-27 data its backtest reports) | Replaced by a β fitted only on earlier dates |
| Kelly | f* = (p·d − 1)/(d − 1) | Implemented with pushes, quarter-Kelly | Verified (maximises E[log growth], test) |
| Kelly | Fractional Kelly / Monte Carlo | Missing | `kelly-sim`: historical, day-bootstrap, MC under model and under market truth; per-bet/game/day caps |
| Metrics | Brier, log loss, calibration bins, ECE | Implemented | Spiegelhalter z added to `stats.py` (not yet in the API) |
| Settlement | Push / void / tie rules | Implemented (props push + DNP void, NFL tie push, soccer 90-min) | — |
| NFL | Market probability for grader/combos | **Weak**: spread → Normal(13.5) pulls favourites toward 50% | De-vigged moneyline when available (2,440 games: log loss 0.6088 vs 0.6104; 70–80% bucket observed 76.0%, ML 74.9%, spread 71.6%) |

## 2. Prioritised weaknesses (by expected impact)

1. **Inflated value picks.** 17 of the 20 live moneyline picks were Polymarket prices bought at the mid with no fee;
   live winners went 14 bets, −25% ROI, beat the close 36%. Fixed (executable prices + edge labels).
2. **No uncertainty on edges.** Raw model props EV ≥ 3% lose −3.6% (CI −6.3% to −0.8%). Fixed with β.
3. **Overstated parlay payouts.** NFL safer 3-leg shown $1 → 2.63, a book pays 1.93 (compounded margin 11.3%,
   plus the spread proxy). Fixed.
4. **Unproven records shown without error bars.** Fixed (CIs, p-values, "not yet distinguishable from luck").
5. **Data gap.** 55 NBA games (Nov 27 – Dec 3) stuck in `unknown` because the daily sync only looked back 14 days
   after a 3½-week pause; 4 value picks never settled. Backfilled; daily lookback now 45 days (only unfinished games
   are fetched, so it costs nothing).
6. Look-ahead in the prop blend weight (see table). Fixed.

## 3. Results (chronological, no look-ahead)

**De-vig methods** (`polypicker devig-eval`; log loss, lower is better; paired game-clustered bootstrap vs proportional):

| Market | n | Overround | Proportional | Best other | p (better) |
|---|---|---|---|---|---|
| NBA ML close | 17,058 | 4.4% | 0.57972 | power 0.57890 | 0.21 |
| NBA props close | 74,028 | 6.6% | **0.68922** | additive 0.68933 (worse) | — |
| NBA props open | 74,029 | 6.7% | **0.69887** | additive 0.70202 (worse) | — |
| NFL ML close | 1,137 | 4.1% | 0.60926 | odds-ratio 0.60902 | 0.40 |
| Soccer 1X2 Pinnacle close | 11,605 | 2.7% | 0.96867 | additive 0.96850 | 0.17 |
| Soccer 1X2 avg close | 12,459 | 4.7% | 0.97052 | Shin 0.97019 | 0.02 (BH ≈ 0.2) |

In two-way markets Shin equals additive exactly (known identity, confirmed). Gains are ≤ 0.0008 log loss, none
survive multiple-testing correction, and proportional is clearly best on props. **Kept proportional.**

**Edge shrinkage β** (fitted on earlier dates only): props 0.20 ± 0.05 (n 8,952 sides, 258 games); winners
0.72 ± 0.33 (1,602 games 2025–27; early in the sample it was indistinguishable from 0).

**Value rules** (`polypicker edge-eval`; same games for every rule; ROI per 1-unit bet, 95% CI):

| Rule | Props bets | Props ROI | Props beat close | Winners bets | Winners ROI |
|---|---|---|---|---|---|
| Current (fixed blend / market-aware p) | 864 | +1.4% [−4.8, +7.6] | 67.6% | 111 | −3.5% [−19, +13] |
| Raw model | 4,876 | −3.6% [−6.3, −0.8] | 60.6% | 111 | −3.5% |
| Fitted β, EV ≥ 3% (**adopted**) | 314 | +2.9% [−7.3, +13.7] | 68.2% | 11 | +21.8% [−34, +74] |
| `value` label only | 71 | +10.9% [−10.7, +33.0] | 71.8% (p = 0.0002) | 0 | — |

No ROI is significant after Benjamini–Hochberg. Beat-the-close is significant for every prop rule, but backtest
prop forecasts are made on game day against lines that opened earlier, so live CLV will be smaller. The adopted
rule is better on every metric while betting less, and is the only one whose parameter is estimated without
look-ahead; for winners it correctly makes almost no claims.

**Kelly** (`polypicker kelly-sim`, props 2026-27, caps 5% bet / 10% game / 30% day):

| Rule · fraction | Historical final | Max drawdown | Bootstrap P(loss) | If the market is right: median final |
|---|---|---|---|---|
| Fitted β · ¼ | 1.37 | 9% | 10% | 0.77 |
| Fitted β · ½ | 1.40 | 16% | 19% | 0.68 |
| Fitted β · full | 1.13 | 30% | 42% | 0.60 |
| Current · ¼ | 1.16 | 19% | 32% | 0.56 |

Full Kelly grows *less* than quarter Kelly: the edge estimates are too high. Quarter-Kelly stays.

**Arbitrage** (`polypicker arb-scan`): prices captured at the same moment (Odds API: 47 NFL, 62 soccer markets)
show **0** arbs; prices captured at different times show "arbs" in 15–60% of games with "returns" up to 367%
(stale quotes). Not shipped.

## 4. Files

New: `backend/polypicker/pricing.py`, `stats.py`, `edge.py`, `research/{devig_eval,edge_eval,kelly_sim,arb_scan}.py`,
`tests/test_pricing.py`, `tests/test_stats_edge.py`.
Changed: `ml/value.py` (candidate builders, edge-labelled live picks, executable Polymarket prices, price CLV,
edge fits), `etl/sources/polymarket.py` (bid/ask/fee), `etl/sources/espn_odds.py`, `grader.py`, `combos.py`
(book payouts, NFL moneyline market), `api/routers/predictions.py` (labels, evidence, no stale picks),
`db/models.py` + `db/schema.py` (new columns), `cli.py` (`edge-fit` in `run-all`, research commands, 45-day sync),
`web/app/[lang]/nba/value/page.tsx`, `web/components/{Combos,ComboGrader}.tsx`, `web/lib/i18n/es.json`, READMEs.
Tests: 205 → 238 passing. The refactored backtests reproduce the previous outputs exactly.

## 5. Remaining limitations

* Prop β comes from one season of backtest forecasts (258 games through 2026-11-23); older prop backtests were
  compacted away. Re-running `polypicker backtest --season 2026` extends it.
* β is linear: a huge disagreement (often a data problem, e.g. minutes) is shrunk by the same share as a small one.
* 12 already-graded Polymarket picks were priced at the mid (no historical asks exist); the winners record
  includes them. Kalshi's fee schedule couldn't be retrieved (rate-limited), so Kalshi is never used as a price.
* NFL and soccer have no value finder: their models take the market as an input and match it, and executable prices
  are only partly stored (soccer `soccer_odds` keeps de-vigged numbers only). Soccer combos still pay at model odds.
* Live stake guidance is per bet; it doesn't cap cumulative exposure on one game (the simulation does).
* Spiegelhalter calibration test exists but isn't yet on the performance endpoints.
