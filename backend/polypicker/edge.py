"""Edge validation: how much of the model's disagreement with the market is real, and is what's left worth a bet?

A model probability ``p`` that differs from the market's no-vig probability ``m`` is not by itself an edge.
Historically, the outcome moves only part of the way from ``m`` toward ``p``. We measure that share:

    y - m = beta * (p - m) + noise          (least squares through the origin, game-clustered standard error)

``beta = 1`` would mean the model's disagreements are fully right, ``0`` that the market already knew
everything (the model adds nothing). The adjusted probability ``p* = m + beta (p - m)`` is the
calibrated estimate; with ``beta``'s standard error we get a conservative ``p_lo = m + beta_lo (p - m)``
(one-sided, ``z`` s.e. below; never above ``p*``). A bet is classified as

* ``value``          EV at p_lo is above the cost buffer: the edge survives estimation error;
* ``marginal``       EV at p* is positive but not at p_lo;
* ``no_edge``        EV at p* is at or below zero after costs;
* ``insufficient``   not enough settled history to estimate beta (fewer than ``MIN_FIT`` bets).

``beta`` is fitted only on bets settled before the one being judged (chronological), so it never sees the
future. This generalises the fixed props blend (30% model / 70% market = a fixed beta of 0.3).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from polypicker.pricing import expected_value

MIN_FIT = 300          # settled bets before beta is trusted
Z_LOWER = 1.645        # one-sided 95% bound on beta


@dataclass(frozen=True)
class Shrinkage:
    beta: float
    se: float
    n: int
    clusters: int

    @property
    def beta_lo(self) -> float:
        return max(0.0, min(self.beta, self.beta - Z_LOWER * self.se))

    def as_dict(self) -> dict:
        return {"beta": round(self.beta, 4), "se": round(self.se, 4), "beta_lo": round(self.beta_lo, 4),
                "n": self.n, "clusters": self.clusters}


def fit_shrinkage(p_model: Sequence[float], p_market: Sequence[float], y: Sequence[float],
                  clusters: Sequence | None = None) -> Shrinkage | None:
    """OLS of (y - m) on (p - m) without intercept, with a cluster-robust (sandwich) standard error."""
    p, m, yy = (np.asarray(a, float) for a in (p_model, p_market, y))
    ok = np.isfinite(p) & np.isfinite(m) & np.isfinite(yy)
    p, m, yy = p[ok], m[ok], yy[ok]
    x, r = p - m, yy - m
    sxx = float((x * x).sum())
    if p.size < 2 or sxx <= 0:
        return None
    beta = float((x * r).sum() / sxx)
    e = r - beta * x
    if clusters is None:
        g = np.arange(p.size).astype(str)
    else:
        g = np.asarray(clusters, object)[ok].astype(str)
    uniq, inv = np.unique(g, return_inverse=True)
    score = np.bincount(inv, weights=x * e, minlength=uniq.size)
    k = uniq.size
    adj = k / (k - 1) if k > 1 else 1.0
    se = math.sqrt(adj * float((score ** 2).sum())) / sxx
    return Shrinkage(beta, se, int(p.size), int(k))


def adjusted_p(p_model: float, p_market: float, beta: float) -> float:
    return min(1.0, max(0.0, p_market + beta * (p_model - p_market)))


def classify(q_model: float, q_market: float | None, d: float, shrink: Shrinkage | None, *,
             p_push: float = 0.0, cost: float = 0.0) -> dict:
    """Edge verdict for one bet at decimal price ``d``. ``q_model`` / ``q_market`` are the probabilities of the
    side winning given no push (what a two-way price quotes); ``p_push`` is the model's push probability, so
    P(win) = q (1 - p_push). ``cost`` is an extra per-unit buffer (fees not already in ``d``, slippage)."""
    def ev_of(q: float) -> float:
        return expected_value(q * (1 - p_push), d, p_push) - cost
    raw_ev = ev_of(q_model) + cost
    if q_market is None or shrink is None or shrink.n < MIN_FIT:
        return {"label": "insufficient", "ev_raw": raw_ev, "p_adj": None, "ev_adj": None, "ev_lo": None}
    qa = adjusted_p(q_model, q_market, shrink.beta)
    ql = adjusted_p(q_model, q_market, shrink.beta_lo)
    # EV is linear in beta, so the conservative value over [beta_lo, beta] sits at an end (on a side the model
    # rates below the market a smaller beta *raises* the probability, hence the min)
    ev_adj = ev_of(qa)
    ev_lo = min(ev_adj, ev_of(ql))
    label = "value" if ev_lo > 0 else "marginal" if ev_adj > 0 else "no_edge"
    return {"label": label, "ev_raw": raw_ev, "p_adj": qa * (1 - p_push), "ev_adj": ev_adj, "ev_lo": ev_lo}
