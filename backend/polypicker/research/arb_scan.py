"""How often did the stored prices show a cross-book arbitrage (``polypicker arb-scan``)? Research only.

For each game the best price per outcome across books gives A = sum(1/d_best); A < 1 is a theoretical arb
returning 1/A - 1. Caveats, why this is research and not a feature: the stored prices weren't captured at the same
instant (a "gap" between a fresh and a stale quote is usually just staleness), books limit and void obvious
errors, and the ESPN/football-data "max" prices include books that may not be available to a given bettor.

Sources: NBA ``nba_odds_books`` (opening and closing moneylines; multi-book mainly 2023-24), NFL
``nfl_market_prices`` sportsbook moneylines, soccer ``soccer_odds_snapshots`` (same fetch instant per call, so
the cleanest test) and football-data.co.uk ``Max`` closing 1X2 (best across books).
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np
from sqlalchemy import Engine, text

from polypicker.pricing import american_to_decimal, arbitrage


def _summary(found: list[float], n_markets: int) -> dict:
    a = np.array(found)
    return {"markets": n_markets, "arbs": int((a < 1).sum()) if a.size else 0,
            "arb_rate": round(float((a < 1).mean()), 5) if a.size else None,
            "median_booksum_best": round(float(np.median(a)), 5) if a.size else None,
            "best_return": round(float(1 / a.min() - 1), 5) if a.size else None,
            "returns_over_1pct": int((1 / a - 1 > 0.01).sum()) if a.size else 0}


def _q(engine: Engine, sql: str) -> list:
    with engine.connect() as c:
        return c.execute(text(sql)).all()


def two_way_ml(rows: list) -> dict:
    """rows: (market key, home_ml, away_ml) one per book."""
    best: dict = defaultdict(lambda: [0.0, 0.0])
    books: dict = defaultdict(int)
    for key, h, a in rows:
        dh, da = american_to_decimal(h), american_to_decimal(a)
        if not dh or not da:
            continue
        b = best[key]
        b[0], b[1] = max(b[0], dh), max(b[1], da)
        books[key] += 1
    vals = [arbitrage(v)["A"] for k, v in best.items() if books[k] >= 2]
    return _summary(vals, len(vals))


def run(engine: Engine, soccer_rows: list[dict] | None = None) -> dict:
    out = {}
    for when, h, a in (("open", "home_ml_open", "away_ml_open"), ("close", "home_ml", "away_ml")):
        out[f"nba_moneyline_{when}"] = two_way_ml(_q(engine, f"SELECT game_id, {h}, {a} FROM nba_odds_books"))
    out["nfl_moneyline_live"] = two_way_ml(_q(engine, """SELECT game_id, home_ml, away_ml FROM nfl_market_prices
                                                         WHERE source NOT IN ('kalshi', 'polymarket', 'espn', 'Betfair')"""))
    snaps = _q(engine, """SELECT game_id, fetched_at, provider, home_dec, draw_dec, away_dec FROM soccer_odds_snapshots
                          WHERE provider NOT IN ('Betfair', 'Matchbook')""")
    best: dict = defaultdict(lambda: [0.0, 0.0, 0.0])
    n: dict = defaultdict(int)
    for gid, at, _, *d in snaps:
        k = (gid, at)
        best[k] = [max(x, y) for x, y in zip(best[k], d, strict=True)]
        n[k] += 1
    vals = [arbitrage(v)["A"] for k, v in best.items() if n[k] >= 2]
    out["soccer_1x2_snapshots"] = _summary(vals, len(vals))
    if soccer_rows:
        vals = []
        for r in soccer_rows:
            try:
                d = [float(r[c]) for c in ("MaxCH", "MaxCD", "MaxCA")]
            except (KeyError, TypeError, ValueError):
                continue
            if all(x > 1 for x in d):
                vals.append(arbitrage(d)["A"])
        out["soccer_1x2_fdcuk_max_close"] = _summary(vals, len(vals))
    return out
