"""Fractional-Kelly bankroll research on the NBA prop backtest (``polypicker kelly-sim``). Research only: nothing
here feeds the product's stake guidance beyond confirming it.

Sizing: each bet gets ``fraction * f*`` of the bankroll at the start of its date (``f* = (b p - q) / b`` with pushes,
``polypicker.pricing.kelly_fraction``), using the probability the rule bet on. Bets on one date are placed at
once, so exposure is capped: per bet, per game (same-game props are correlated: one player's minutes move every
line in that game) and per date; caps scale stakes down proportionally.

Three outcome models:
* ``historical``: what actually happened, in order (one path).
* ``bootstrap``: dates resampled with replacement from the real results (keeps same-day / same-game correlation,
  assumes nothing about probabilities).
* ``mc_model`` / ``mc_market``: independent outcomes drawn from our probability (best case: the model is right)
  or from the market's no-vig probability (the null: the market is right and every "edge" is noise).
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np

from polypicker.pricing import kelly_fraction

FRACTIONS = (0.25, 0.5, 1.0)
CAPS = {"bet": 0.05, "game": 0.10, "day": 0.30}


def stakes(day_bets: list[dict], fraction: float, caps: dict = CAPS) -> np.ndarray:
    f = np.array([min(caps["bet"], fraction * kelly_fraction(b["p"], b["dec"], b["p_push"])) for b in day_bets])
    by_game: dict = defaultdict(list)
    for i, b in enumerate(day_bets):
        by_game[b["game_id"]].append(i)
    for idx in by_game.values():
        s = f[idx].sum()
        if s > caps["game"]:
            f[idx] *= caps["game"] / s
    if f.sum() > caps["day"]:
        f *= caps["day"] / f.sum()
    return f


def path_metrics(day_returns: np.ndarray) -> dict:
    """day_returns: bankroll return per date (fraction). Bankroll starts at 1."""
    wealth = np.cumprod(1 + day_returns)
    peak = np.maximum.accumulate(np.concatenate([[1.0], wealth]))[1:]
    dd = 1 - wealth / peak
    neg = day_returns[day_returns < 0]
    return {"final": float(wealth[-1]) if wealth.size else 1.0, "max_drawdown": float(dd.max()) if dd.size else 0.0,
            "daily_vol": float(day_returns.std(ddof=1)) if day_returns.size > 1 else 0.0,
            "downside_dev": float(np.sqrt((neg ** 2).sum() / max(1, day_returns.size))),
            "worst_day": float(day_returns.min()) if day_returns.size else 0.0}


def _days(bets: list[dict]) -> list[list[dict]]:
    g: dict = defaultdict(list)
    for b in bets:
        g[b["date"]].append(b)
    return [g[d] for d in sorted(g)]


def _day_return(day: list[dict], f: np.ndarray, profit: np.ndarray) -> float:
    return float((f * profit).sum())


def simulate(bets: list[dict], fraction: float, n_sims: int = 2000, seed: int = 11) -> dict:
    """bets need: date, game_id, p (sizing probability), q_market, p_push, dec, profit (realised)."""
    days = _days(bets)
    if not days:
        return {"bets": 0}
    rng = np.random.default_rng(seed)
    f_days = [stakes(d, fraction) for d in days]
    real = [np.array([b["profit"] for b in d]) for d in days]
    hist = path_metrics(np.array([_day_return(d, f, p) for d, f, p in zip(days, f_days, real, strict=True)]))

    def summarize(runs: list[dict]) -> dict:
        fin = np.array([r["final"] for r in runs])
        mdd = np.array([r["max_drawdown"] for r in runs])
        return {"median_final": round(float(np.median(fin)), 4), "p05_final": round(float(np.quantile(fin, 0.05)), 4),
                "p95_final": round(float(np.quantile(fin, 0.95)), 4), "p_loss": round(float((fin < 1).mean()), 4),
                "median_max_drawdown": round(float(np.median(mdd)), 4),
                "p_drawdown_over_50pct": round(float((mdd > 0.5).mean()), 4)}

    boot = []
    for _ in range(n_sims):
        pick = rng.integers(0, len(days), len(days))
        boot.append(path_metrics(np.array([_day_return(days[i], f_days[i], real[i]) for i in pick])))

    def mc(prob_key: str) -> dict:
        runs = []
        for _ in range(n_sims):
            rets = []
            for d, f in zip(days, f_days, strict=True):
                pw = np.array([b[prob_key] for b in d])
                pp = np.array([b["p_push"] for b in d])
                u = rng.random(len(d))
                prof = np.where(u < pw, np.array([b["dec"] for b in d]) - 1, np.where(u < pw + pp, 0.0, -1.0))
                rets.append(float((f * prof).sum()))
            runs.append(path_metrics(np.array(rets)))
        return summarize(runs)

    return {"bets": len(bets), "dates": len(days), "fraction": fraction,
            "avg_stake": round(float(np.mean(np.concatenate(f_days))), 5),
            "historical": {k: round(v, 4) for k, v in hist.items()}, "bootstrap": summarize(boot),
            "mc_model": mc("p"), "mc_market": mc("p_market_win")}


def run(engine, season: int = 2026, n_sims: int = 2000) -> dict:
    from polypicker.ml.value import MAX_PUBLISH_EV, MIN_PUBLISH_EV, prop_candidates
    from polypicker.research.edge_eval import annotate
    cands, _ = annotate(prop_candidates(engine, season), fit_side="over")
    rules = {
        "current (fixed blend, EV >= 3%)": [dict(c) for c in cands if MIN_PUBLISH_EV <= c["ev"] <= MAX_PUBLISH_EV],
        "shrunk p (fitted beta), EV >= 3%": [{**c, "p": c["p_adj_win"]} for c in
                                              ({**c, "p_adj_win": c["q_market"] + c["beta"] * (c["q_model"] - c["q_market"])}
                                               for c in cands)
                                              if c["ev_adj"] is not None and MIN_PUBLISH_EV <= c["ev_adj"] <= MAX_PUBLISH_EV],
    }
    out = {}
    for name, bets in rules.items():
        for b in bets:
            if name.startswith("shrunk"):
                b["p"] = b["p"] * (1 - b["p_push"])
            b["p_market_win"] = b["q_market"] * (1 - b["p_push"])
        out[name] = [simulate(bets, f, n_sims) for f in FRACTIONS]
    return {"season": season, "caps": CAPS, "rules": out}
