"""Odds and pricing maths shared by every sport: conversions, bookmaker margin, margin removal (de-vig),
expected value, Kelly, arbitrage, parlay margin compounding and closing-line value.

Conventions
-----------
* ``d`` is decimal odds (total return per 1 staked, stake included). The break-even probability of a price
  is ``q = 1 / d`` (the *implied* probability). Implied probabilities include the bookmaker's margin and are
  not estimates of the true probability.
* A market's booksum ``S = sum(q_i)`` over a complete set of mutually exclusive outcomes. ``S - 1`` is the
  overround. The margin is often quoted as ``1 - 1/S`` (the bookmaker's expected take per unit staked
  across all outcomes when stakes are proportional to q_i); both are reported, as they differ (S = 1.05 ->
  overround 5.0%, margin 4.76%).
* De-vig methods turn the q_i into probabilities summing to 1. They are *models* of how the bookmaker
  spread the margin, not facts. ``proportional`` (q_i / S) puts margin on each outcome in proportion to
  its price; ``power``, ``shin`` and ``odds_ratio`` load more margin onto longshots (favourite-longshot bias).
  Which one best predicts outcomes is an empirical question (see ``polypicker devig-eval``).
* Prediction-market prices are probabilities already (price of a contract paying 1). Buying at ask ``a``
  with a taker fee ``fee = C * rate * a * (1 - a)`` (Polymarket, docs.polymarket.com/polymarket-learn/
  trading/fees) gives effective decimal odds ``1 / (a * (1 + rate * (1 - a)))``.

All functions are pure; inputs that can't be priced return None rather than a guess.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Literal

DevigMethod = Literal["proportional", "additive", "power", "shin", "odds_ratio"]
DEVIG_METHODS: tuple[DevigMethod, ...] = ("proportional", "additive", "power", "shin", "odds_ratio")
POLYMARKET_SPORTS_TAKER_RATE = 0.05     # feeSchedule.rate on NBA game markets (Gamma API, 2026-12), takers only


# ---------------------------------------------------------------- conversions

def american_to_decimal(a: float | int | None) -> float | None:
    """+150 -> 2.5, -200 -> 1.5. Values strictly between -100 and +100 aren't American odds (None)."""
    if a is None:
        return None
    a = float(a)
    if not math.isfinite(a) or -100 < a < 100:
        return None
    return 1 + a / 100 if a > 0 else 1 + 100 / -a


def decimal_to_american(d: float | None) -> int | None:
    if d is None or not math.isfinite(d) or d <= 1:
        return None
    return round((d - 1) * 100) if d >= 2 else round(-100 / (d - 1))


def implied(d: float | None) -> float | None:
    """Break-even probability q = 1/d of a decimal price."""
    return None if d is None or not math.isfinite(d) or d <= 1 else 1 / d


def prob_to_decimal(p: float | None) -> float | None:
    """Fair decimal odds of a probability (no margin)."""
    return None if p is None or not 0 < p < 1 else 1 / p


def prediction_market_decimal(ask: float | None, taker_rate: float = 0.0) -> float | None:
    """Effective decimal odds of buying a binary contract at ``ask`` (0..1) paying a taker fee of
    ``rate * a * (1 - a)`` per share: cost per share ``a * (1 + rate * (1 - a))``, payout 1."""
    if ask is None or not 0 < ask < 1:
        return None
    return 1 / (ask * (1 + taker_rate * (1 - ask)))


# ---------------------------------------------------------------- margin

def booksum(decimals: Sequence[float]) -> float | None:
    """S = sum(1/d_i) of a complete market (None if any price is missing/invalid)."""
    q = [implied(d) for d in decimals]
    return None if not q or any(x is None for x in q) else sum(q)   # type: ignore[arg-type]


def overround(decimals: Sequence[float]) -> float | None:
    """S - 1."""
    s = booksum(decimals)
    return None if s is None else s - 1


def margin(decimals: Sequence[float]) -> float | None:
    """1 - 1/S: the share of total stakes a balanced book keeps."""
    s = booksum(decimals)
    return None if s is None else 1 - 1 / s


# ---------------------------------------------------------------- de-vig

def _bisect(f, lo: float, hi: float, tol: float = 1e-12, it: int = 200) -> float:
    flo = f(lo)
    for _ in range(it):
        mid = (lo + hi) / 2
        fm = f(mid)
        if abs(fm) < tol or hi - lo < tol:
            return mid
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


def _shin(q: list[float], s: float) -> list[float]:
    """Shin (1993) via Jullien & Salanie: p_i = (sqrt(z^2 + 4(1-z) q_i^2 / S) - z) / (2(1-z)), with the
    insider share z in [0, 1) solved so the p_i sum to 1. At z = 0 this is proportional."""
    def p_of(z: float) -> list[float]:
        return [(math.sqrt(z * z + 4 * (1 - z) * x * x / s) - z) / (2 * (1 - z)) for x in q]
    # sum(p) decreases in z from sum(q)/sqrt(S) = sqrt(S) > 1 at z = 0
    z = _bisect(lambda z: sum(p_of(z)) - 1, 0.0, 0.999)
    return p_of(z)


def devig(decimals: Sequence[float], method: DevigMethod = "proportional") -> list[float] | None:
    """Margin-free probabilities for a complete market of mutually exclusive outcomes (2-way or n-way).

    A booksum below 1 (a cross-book "best price" set or an exchange) has no margin to remove in the sense
    these models assume; it is renormalised proportionally whatever the method. Returns None if a price is
    invalid or a method yields a negative probability (``additive`` on long shots)."""
    q = [implied(d) for d in decimals]
    if len(q) < 2 or any(x is None for x in q):
        return None
    q = [float(x) for x in q]   # type: ignore[arg-type]
    s = sum(q)
    if method == "proportional" or s <= 1 + 1e-12:
        return [x / s for x in q]
    if method == "additive":
        out = [x - (s - 1) / len(q) for x in q]
        return out if min(out) > 0 else None
    if method == "power":
        # p_i = q_i^k; sum is decreasing in k, = S > 1 at k = 1
        k = _bisect(lambda k: sum(x ** k for x in q) - 1, 1.0, 100.0)
        return [x ** k for x in q]
    if method == "shin":
        return _shin(q, s)
    if method == "odds_ratio":
        # p_i = q_i / (c + q_i - c q_i) (Cheung 2015): odds(p_i) = odds(q_i) / c; sum decreasing in c
        k = _bisect(lambda c: sum(x / (c + x - c * x) for x in q) - 1, 1.0, 1e6)
        return [x / (k + x - k * x) for x in q]
    raise ValueError(f"unknown de-vig method {method!r}")


def devig_two_way(d_a: float | None, d_b: float | None, method: DevigMethod = "proportional") -> float | None:
    """Margin-free probability of side A of a two-way market."""
    if d_a is None or d_b is None:
        return None
    p = devig([d_a, d_b], method)
    return None if p is None else p[0]


def devig_american_two_way(a: float | int | None, b: float | int | None,
                           method: DevigMethod = "proportional") -> float | None:
    return devig_two_way(american_to_decimal(a), american_to_decimal(b), method)


# ---------------------------------------------------------------- value

def expected_value(p: float, d: float, p_push: float = 0.0) -> float:
    """Expected profit per unit staked. Win (d-1) with p, stake back on a push, lose 1 otherwise:
    EV = p(d-1) - (1-p-p_push) = p*d - 1 + p_push. With no push this is the textbook p*d - 1."""
    return p * (d - 1) - (1 - p - p_push)


def probability_edge(p: float, d: float) -> float:
    """p - 1/d: how far our probability is above the price's break-even (margin included). Note EV = d * edge
    when there are no pushes, so the two always agree in sign but not in size."""
    return p - 1 / d


def kelly_fraction(p: float, d: float, p_push: float = 0.0) -> float:
    """Full-Kelly stake share for a single bet, with pushes: f* = (b p - q) / b, b = d - 1, q = 1 - p - p_push.
    With no push this is (p d - 1) / (d - 1). Never negative (no bet)."""
    b = d - 1
    if b <= 0:
        return 0.0
    return max(0.0, (b * p - (1 - p - p_push)) / b)


def settle_profit(won: bool | None, d: float) -> float:
    """Profit of a 1-unit bet: d - 1 if won, -1 if lost, 0 on push / void (None)."""
    if won is None:
        return 0.0
    return d - 1 if won else -1.0


# ---------------------------------------------------------------- arbitrage

def arbitrage(best_decimals: Sequence[float]) -> dict | None:
    """Cross-book arbitrage on a complete market given the best price per outcome:
    A = sum(1/d_i); an arb exists iff A < 1, locking a return of 1/A - 1 with stakes s_i = (1/d_i)/A.
    Before acting on one: prices go stale, books limit or void palpable errors, and fees apply."""
    a = booksum(best_decimals)
    if a is None:
        return None
    return {"A": a, "is_arb": a < 1, "return": 1 / a - 1,
            "stakes": [(1 / d) / a for d in best_decimals]}


def middle(over_line: float, under_line: float) -> dict | None:
    """Totals middle: over at a lower line, under at a higher one. Both win if the final total lands
    strictly between (an integer line landing exactly on it pushes that side). Returns the window or None."""
    if over_line >= under_line:
        return None
    lo, hi = math.floor(over_line) + 1, math.ceil(under_line) - 1
    return {"over_line": over_line, "under_line": under_line, "both_win": (lo, hi) if lo <= hi else None,
            "width": under_line - over_line}


# ---------------------------------------------------------------- parlays

def parlay_decimal(decimals: Sequence[float]) -> float:
    return math.prod(decimals)


def parlay_margin(decimals: Sequence[float], fair_probs: Sequence[float]) -> float:
    """Compounded house edge of an independent-legs parlay: 1 - prod(p_i * d_i). With a per-leg margin m
    (p_i d_i = 1 - m) it is 1 - (1-m)^n, so it grows with every leg. Correlated legs need the joint
    probability instead of the product (use ``parlay_margin_joint``)."""
    return 1 - math.prod(p * d for p, d in zip(fair_probs, decimals, strict=True))


def parlay_margin_joint(decimals: Sequence[float], p_joint: float) -> float:
    """House edge when the legs' joint probability is known (same-game / correlated legs)."""
    return 1 - p_joint * math.prod(decimals)


# ---------------------------------------------------------------- closing line value

def clv(d_entry: float | None, d_close: float | None, p_entry: float | None = None,
        p_close: float | None = None) -> dict:
    """Closing-line value of a bet taken at ``d_entry``.

    * ``price``: d_entry / d_close - 1 (> 0 = got a better price than the close). Raw prices include the margin,
      so compare at the same book or use the no-vig probabilities.
    * ``prob``: p_close - p_entry, the change in the no-vig probability of our side between entry and close
      (> 0 = the market moved toward us). Prefer this one: it is margin-free.
    * ``ev_at_close``: d_entry * p_close - 1, our price's EV if the closing no-vig line is the truth.
    """
    out: dict = {"price": None, "prob": None, "ev_at_close": None}
    if d_entry and d_close and d_entry > 1 and d_close > 1:
        out["price"] = d_entry / d_close - 1
    if p_entry is not None and p_close is not None:
        out["prob"] = p_close - p_entry
    if d_entry and p_close is not None:
        out["ev_at_close"] = d_entry * p_close - 1
    return out
