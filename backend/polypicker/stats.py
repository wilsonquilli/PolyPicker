"""Inference helpers for betting records: is a ROI / beat-the-close rate / log-loss gap distinguishable from luck?

Why these and not a plain win rate: bet profits are heavy-tailed (a +400 winner is 4 units, a loss is 1), so
ROI needs a mean test on profits, not a binomial test on wins; bets on the same game or day are correlated,
so resampling is by cluster; and scanning several EV thresholds / stats is several tests at once, so p-values
are adjusted (Benjamini-Hochberg). All tests are one-sided where the claim is one-sided ("ROI > 0").
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
from scipy import stats as st


def mean_ci(x: Sequence[float], conf: float = 0.95) -> tuple[float, float, float] | None:
    """(mean, lo, hi) with a t interval. None below 2 observations."""
    a = np.asarray(x, float)
    a = a[np.isfinite(a)]
    if a.size < 2:
        return None
    m, se = float(a.mean()), float(a.std(ddof=1) / math.sqrt(a.size))
    h = float(st.t.ppf(0.5 + conf / 2, a.size - 1)) * se
    return m, m - h, m + h


def wilson_ci(k: int, n: int, conf: float = 0.95) -> tuple[float, float] | None:
    if n <= 0:
        return None
    z = float(st.norm.ppf(0.5 + conf / 2))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - h, c + h


def binom_greater(k: int, n: int, p0: float = 0.5) -> float | None:
    """One-sided exact p-value of P(X >= k) for X ~ Binomial(n, p0)."""
    return None if n <= 0 else float(st.binomtest(k, n, p0, alternative="greater").pvalue)


def mean_greater(x: Sequence[float], mu0: float = 0.0) -> float | None:
    """One-sided t-test p-value for mean(x) > mu0."""
    a = np.asarray(x, float)
    a = a[np.isfinite(a)]
    if a.size < 2 or a.std(ddof=1) == 0:
        return None
    t = (a.mean() - mu0) / (a.std(ddof=1) / math.sqrt(a.size))
    return float(st.t.sf(t, a.size - 1))


def cluster_bootstrap_mean(x: Sequence[float], clusters: Sequence | None = None, n_boot: int = 4000,
                           conf: float = 0.95, seed: int = 7) -> dict | None:
    """Mean with a percentile CI and a one-sided p-value for mean > 0, resampling whole clusters (e.g. game
    or date) so correlated bets aren't counted as independent evidence."""
    a = np.asarray(x, float)
    ok = np.isfinite(a)
    a = a[ok]
    if a.size < 2:
        return None
    if clusters is None:
        ids = np.arange(a.size)
    else:
        ids = np.asarray(clusters, object)[ok]
    uniq, inv = np.unique(ids.astype(str), return_inverse=True)
    sums = np.bincount(inv, weights=a, minlength=uniq.size)
    cnts = np.bincount(inv, minlength=uniq.size).astype(float)
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, uniq.size, size=(n_boot, uniq.size))
    means = sums[pick].sum(1) / cnts[pick].sum(1)
    lo, hi = np.quantile(means, [0.5 - conf / 2, 0.5 + conf / 2])
    # p-value of the null "true mean <= 0": share of the recentred bootstrap at or above the observed mean
    obs = float(a.mean())
    p = float(np.mean(means - obs >= obs)) if obs > 0 else 1.0
    return {"mean": obs, "lo": float(lo), "hi": float(hi), "p_value": max(p, 1 / n_boot) if obs > 0 else 1.0,
            "n": int(a.size), "clusters": int(uniq.size)}


def required_n(effect: float, sd: float, alpha: float = 0.05, power: float = 0.8) -> int | None:
    """Bets needed for a one-sided test of mean > 0 to detect a true mean ``effect`` with per-bet s.d. ``sd``:
    n = ((z_(1-alpha) + z_power) * sd / effect)^2. Flat bets at ~even odds have sd ~ 1, so a true +2% ROI
    needs ~15,000 bets and +5% ~2,500."""
    if effect <= 0 or sd <= 0:
        return None
    z = float(st.norm.ppf(1 - alpha) + st.norm.ppf(power))
    return math.ceil((z * sd / effect) ** 2)


def benjamini_hochberg(pvals: Sequence[float | None]) -> list[float | None]:
    """BH-adjusted p-values (false-discovery rate), None passed through."""
    idx = [i for i, p in enumerate(pvals) if p is not None]
    m = len(idx)
    out: list[float | None] = [None] * len(pvals)
    if not m:
        return out
    order = sorted(idx, key=lambda i: pvals[i])   # type: ignore[arg-type, return-value]
    running = 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        running = min(running, float(pvals[i]) * m / rank)   # type: ignore[arg-type]
        out[i] = running
    return out


def paired_loss_test(loss_a: Sequence[float], loss_b: Sequence[float], clusters: Sequence | None = None) -> dict | None:
    """Is forecaster A's mean loss lower than B's? Mean of (a - b) with a cluster-bootstrap CI;
    ``p_value`` is for "A is better" (mean difference < 0)."""
    d = np.asarray(loss_a, float) - np.asarray(loss_b, float)
    r = cluster_bootstrap_mean(-d, clusters)
    if r is None:
        return None
    return {"mean_diff": -r["mean"], "lo": -r["hi"], "hi": -r["lo"], "p_value": r["p_value"], "n": r["n"]}


def spiegelhalter_z(p: Sequence[float], y: Sequence[float]) -> dict | None:
    """Spiegelhalter (1986) calibration test: z = sum((y-p)(1-2p)) / sqrt(sum((1-2p)^2 p(1-p))), N(0,1) under
    perfect calibration. Two-sided p-value; |z| > 2 is evidence of miscalibration."""
    p, y = np.asarray(p, float), np.asarray(y, float)
    v = ((1 - 2 * p) ** 2 * p * (1 - p)).sum()
    if p.size < 10 or v <= 0:
        return None
    z = float(((y - p) * (1 - 2 * p)).sum() / math.sqrt(v))
    return {"z": z, "p_value": float(2 * st.norm.sf(abs(z))), "n": int(p.size)}


def record_significance(profits: Sequence[float], clv_prob: Sequence[float | None], beat: Sequence[bool | None],
                        clusters: Sequence | None = None) -> dict:
    """Evidence summary for a set of settled bets: ROI CI + p-value (cluster bootstrap), mean CLV CI + p-value,
    beat-the-close rate with an exact binomial test vs 50%, and the bets needed to confirm the observed ROI."""
    prof = np.asarray(profits, float)
    roi = cluster_bootstrap_mean(prof, clusters)
    c = [v for v in clv_prob if v is not None]
    clv = cluster_bootstrap_mean(c) if len(c) >= 2 else None
    b = [bool(v) for v in beat if v is not None]
    k = sum(b)
    out = {
        "n": int(prof.size),
        "roi": None if roi is None else {k2: round(v, 4) if isinstance(v, float) else v for k2, v in roi.items()},
        "clv_prob": None if clv is None else {k2: round(v, 5) if isinstance(v, float) else v for k2, v in clv.items()},
        "beat_close": None if not b else {"n": len(b), "rate": round(k / len(b), 4),
                                          "ci": [round(x, 4) for x in wilson_ci(k, len(b))],  # type: ignore[union-attr]
                                          "p_value": round(binom_greater(k, len(b)), 5)},   # type: ignore[arg-type]
    }
    if roi and roi["mean"] > 0 and prof.size >= 2:
        out["bets_needed_for_roi"] = required_n(roi["mean"], float(prof.std(ddof=1)))
    return out
