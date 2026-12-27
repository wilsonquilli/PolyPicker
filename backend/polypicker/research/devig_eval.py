"""Which de-vig method turns real sportsbook prices into the best-calibrated probabilities?

Every method in ``polypicker.pricing.DEVIG_METHODS`` is applied to the same stored prices and scored on what
happened (mean log loss and Brier of the realised outcome). The methods have no fitted parameters (each
market's own prices solve them), so there is nothing to leak; differences vs ``proportional`` are tested with a
game-clustered paired bootstrap. Data, all already collected by PolyPicker or its free sources:

* NBA moneylines: ``nba_odds_books`` (every ESPN-listed book, opening + closing), final games.
* NBA props: ``nba_prop_odds`` over/under (opening + closing), pushes and DNPs excluded.
* NFL moneylines: ``nfl_market_prices`` books with American odds (opening + closing), ties excluded.
* Soccer 1X2 + over/under 2.5: football-data.co.uk CSVs (Pinnacle / market average / Bet365 closing),
  top-5 leagues -- the same files ``soccer fdcuk`` ingests, read raw because the table keeps only
  de-vigged numbers.
"""

from __future__ import annotations

import math
from collections.abc import Iterable

import numpy as np
from sqlalchemy import Engine, text

from polypicker.pricing import DEVIG_METHODS, american_to_decimal, devig, overround
from polypicker.stats import paired_loss_test

EPS = 1e-9


def _score(samples: Iterable[tuple[object, list[float], int]]) -> dict:
    """samples: (cluster id, decimal prices, index of the outcome that happened)."""
    rows = list(samples)
    per = {m: {"ll": [], "br": []} for m in DEVIG_METHODS}
    clusters, over = [], []
    for cid, d, k in rows:
        ps = {m: devig(d, m) for m in DEVIG_METHODS}
        if any(v is None for v in ps.values()):   # additive can go negative on long shots: skip for all
            continue
        clusters.append(cid)
        over.append(overround(d))
        for m, p in ps.items():
            per[m]["ll"].append(-math.log(max(p[k], EPS)))
            per[m]["br"].append(sum((pi - (i == k)) ** 2 for i, pi in enumerate(p)))
    if not clusters:
        return {"n": 0}
    base = per["proportional"]["ll"]
    out = {"n": len(clusters), "clusters": len(set(map(str, clusters))),
           "mean_overround": round(float(np.mean(over)), 4), "methods": {}}
    for m in DEVIG_METHODS:
        r = {"log_loss": round(float(np.mean(per[m]["ll"])), 5), "brier": round(float(np.mean(per[m]["br"])), 5)}
        if m != "proportional":
            t = paired_loss_test(per[m]["ll"], base, clusters)
            if t:
                r["vs_proportional"] = {"diff": round(t["mean_diff"], 6), "ci": [round(t["lo"], 6), round(t["hi"], 6)],
                                        "p_better": round(t["p_value"], 4)}
        out["methods"][m] = r
    out["best"] = min(out["methods"], key=lambda m: out["methods"][m]["log_loss"])
    return out


def _q(engine: Engine, sql: str) -> list:
    with engine.connect() as c:
        return c.execute(text(sql)).all()


def nba_moneyline(engine: Engine, when: str) -> dict:
    h, a = ("home_ml_open", "away_ml_open") if when == "open" else ("home_ml", "away_ml")
    rows = _q(engine, f"""SELECT b.game_id, b.{h}, b.{a}, (g.home_score > g.away_score)::int
                          FROM nba_odds_books b JOIN games g USING (game_id)
                          WHERE g.status = 'final' AND b.{h} IS NOT NULL AND b.{a} IS NOT NULL
                          {'AND b.is_closing' if when == 'close' else ''}""")
    return _score((gid, [american_to_decimal(x), american_to_decimal(y)], 0 if hw else 1)
                  for gid, x, y, hw in rows if american_to_decimal(x) and american_to_decimal(y))


def nba_props(engine: Engine, when: str) -> dict:
    cols = ("line_open", "over_open", "under_open") if when == "open" else ("line", "over", "under")
    rows = _q(engine, f"""SELECT o.game_id, o.{cols[0]}, o.{cols[1]}, o.{cols[2]},
                                 CASE o.stat WHEN 'points' THEN s.points WHEN 'rebounds' THEN s.rebounds ELSE s.assists END
                          FROM nba_prop_odds o JOIN player_game_stats s ON s.game_id = o.game_id AND s.player_id = o.player_id
                          WHERE s.participation = 'played' AND o.{cols[1]} > 1 AND o.{cols[2]} > 1
                          {'AND o.is_closing' if when == 'close' else ''}""")
    return _score((gid, [ov, un], 0 if actual > line else 1)
                  for gid, line, ov, un, actual in rows if line is not None and actual is not None and actual != line)


def nfl_moneyline(engine: Engine, when: str) -> dict:
    h, a = ("home_ml_open", "away_ml_open") if when == "open" else ("home_ml", "away_ml")
    rows = _q(engine, f"""SELECT m.game_id, m.{h}, m.{a}, (g.home_score > g.away_score)::int
                          FROM nfl_market_prices m JOIN nfl_games g USING (game_id)
                          WHERE g.status = 'final' AND g.home_score <> g.away_score
                            AND m.{h} IS NOT NULL AND m.{a} IS NOT NULL""")
    return _score((gid, [american_to_decimal(x), american_to_decimal(y)], 0 if hw else 1)
                  for gid, x, y, hw in rows if american_to_decimal(x) and american_to_decimal(y))


SOCCER_SETS = {"pinnacle_close": ("PSCH", "PSCD", "PSCA"), "avg_close": ("AvgCH", "AvgCD", "AvgCA"),
               "bet365_close": ("B365CH", "B365CD", "B365CA")}
SOCCER_OU = {"pinnacle_close": ("PC>2.5", "PC<2.5"), "avg_close": ("AvgC>2.5", "AvgC<2.5")}


def soccer_rows(seasons: Iterable[int], get=None) -> list[dict]:
    from polypicker.soccer.etl import fdcuk
    get = get or fdcuk.http_get
    out = []
    for div in fdcuk.DIVS.values():
        for s in seasons:
            raw = get(fdcuk.URL.format(code=fdcuk.season_code(s), div=div))
            if raw:
                out += [{**r, "_div": div, "_season": s} for r in fdcuk.read_csv(raw)]
    return out


def soccer(rows: list[dict]) -> dict:
    res = {}
    k_of = {"H": 0, "D": 1, "A": 2}
    for name, cols in SOCCER_SETS.items():
        def it(cols=cols):
            for r in rows:
                k = k_of.get((r.get("FTR") or "").strip())
                try:
                    d = [float(r[c]) for c in cols]
                except (KeyError, TypeError, ValueError):
                    continue
                if k is not None and all(x > 1 for x in d):
                    yield (f"{r['_div']}{r['_season']}{r['Date']}{r['HomeTeam']}", d, k)
        res[f"1x2_{name}"] = _score(it())
    for name, cols in SOCCER_OU.items():
        def it2(cols=cols):
            for r in rows:
                try:
                    d = [float(r[c]) for c in cols]
                    goals = int(r["FTHG"]) + int(r["FTAG"])
                except (KeyError, TypeError, ValueError):
                    continue
                if all(x > 1 for x in d):
                    yield (f"{r['_div']}{r['_season']}{r['Date']}{r['HomeTeam']}", d, 0 if goals > 2.5 else 1)
        res[f"ou25_{name}"] = _score(it2())
    return res


def run(engine: Engine, soccer_seasons: Iterable[int] = range(2019, 2026), soccer_get=None) -> dict:
    out = {}
    for when in ("open", "close"):
        out[f"nba_moneyline_{when}"] = nba_moneyline(engine, when)
        out[f"nba_props_{when}"] = nba_props(engine, when)
        out[f"nfl_moneyline_{when}"] = nfl_moneyline(engine, when)
    if soccer_seasons:
        out.update({f"soccer_{k}": v for k, v in soccer(soccer_rows(soccer_seasons, soccer_get)).items()})
    return out
