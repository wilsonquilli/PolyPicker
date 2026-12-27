"""Chronological comparison of value-bet rules on the NBA backtests (``polypicker edge-eval``).

For every game date the edge shrinkage ``beta`` (``polypicker.edge``) is fitted only on bets settled on earlier
dates, then each rule picks bets for that date. Dates before ``beta`` has ``MIN_FIT`` bets are dropped for every
rule so all rules are scored on the same games. Scored on flat 1-unit ROI (game-clustered bootstrap CI,
one-sided p-value for ROI > 0), closing-line value and beat-the-close rate; p-values across rules are
Benjamini-Hochberg adjusted.
"""

from __future__ import annotations

from collections import defaultdict

from sqlalchemy import Engine

from polypicker.edge import MIN_FIT, classify, fit_shrinkage
from polypicker.ml.value import MAX_PUBLISH_EV, MIN_PUBLISH_EV, prop_candidates, winner_candidates
from polypicker.pricing import expected_value
from polypicker.stats import benjamini_hochberg, record_significance

RULES = {
    "current (fixed blend / market-aware p, EV >= 3%)": lambda c: MIN_PUBLISH_EV <= c["ev"] <= MAX_PUBLISH_EV,
    "raw model p, EV >= 3%": lambda c: MIN_PUBLISH_EV <= c["ev_model"] <= MAX_PUBLISH_EV,
    "shrunk p (fitted beta), EV >= 3%": lambda c: c["ev_adj"] is not None and MIN_PUBLISH_EV <= c["ev_adj"] <= MAX_PUBLISH_EV,
    "value label (EV > 0 at beta lower bound)": lambda c: c["label"] == "value" and c["ev_adj"] <= MAX_PUBLISH_EV,
}


def annotate(cands: list[dict], fit_side: str) -> tuple[list[dict], list[dict]]:
    """Adds ev_model / label / ev_adj / ev_lo / beta to each candidate using only earlier dates; returns
    (annotated candidates after warm-up, beta path)."""
    by_date: dict = defaultdict(list)
    for c in cands:
        by_date[c["date"]].append(c)
    hist = {"p": [], "m": [], "y": [], "g": []}
    out, path = [], []
    for day in sorted(by_date):
        sh = fit_shrinkage(hist["p"], hist["m"], hist["y"], hist["g"]) if len(hist["p"]) >= 2 else None
        if sh is not None and sh.n >= MIN_FIT:
            path.append({"date": str(day), **sh.as_dict()})
            for c in by_date[day]:
                if c["q_market"] is None:
                    continue
                v = classify(c["q_model"], c["q_market"], c["dec"], sh, p_push=c["p_push"])
                out.append({**c, "ev_model": expected_value(c["q_model"] * (1 - c["p_push"]), c["dec"], c["p_push"]),
                            "label": v["label"], "ev_adj": v["ev_adj"], "ev_lo": v["ev_lo"], "beta": sh.beta})
        for c in by_date[day]:   # settle this date into the history used from tomorrow on
            if c["side"] == fit_side and c["y"] is not None and c["q_market"] is not None:
                hist["p"].append(c["q_model"]); hist["m"].append(c["q_market"])
                hist["y"].append(c["y"]); hist["g"].append(c["game_id"])
    return out, path


def score(cands: list[dict]) -> dict:
    res = {}
    for name, rule in RULES.items():
        bets = [c for c in cands if rule(c) and c["result"] != "void"]
        sig = record_significance([b["profit"] for b in bets], [b["clv_prob"] for b in bets],
                                  [b["beat_close"] for b in bets], [b["game_id"] for b in bets])
        res[name] = sig
    adj = benjamini_hochberg([(r["roi"] or {}).get("p_value") for r in res.values()])
    for r, a in zip(res.values(), adj, strict=True):
        if r["roi"]:
            r["roi"]["p_bh"] = None if a is None else round(a, 4)
    return res


def run(engine: Engine, prop_season: int = 2026, winner_seasons: tuple[int, ...] = (2025, 2026)) -> dict:
    props, ppath = annotate(prop_candidates(engine, prop_season), fit_side="over")
    wc = [c for s in winner_seasons for c in winner_candidates(engine, s)]
    wins, wpath = annotate(wc, fit_side="home")
    return {"props": {"season": prop_season, "scored_candidates": len(props), "beta_path": ppath[:: max(1, len(ppath) // 12)]
                      + ppath[-1:], "rules": score(props)},
            "winners": {"seasons": list(winner_seasons), "scored_candidates": len(wins),
                        "beta_path": wpath[:: max(1, len(wpath) // 12)] + wpath[-1:], "rules": score(wins)}}
