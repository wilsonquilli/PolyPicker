"""Inference helpers (polypicker/stats.py) and edge shrinkage / classification (polypicker/edge.py)."""

from datetime import date, timedelta

import numpy as np
import pytest

from polypicker import edge, stats
from polypicker.etl.sources.polymarket import home_quote, taker_fee_rate


def test_wilson_and_binomial():
    lo, hi = stats.wilson_ci(50, 100)
    assert lo == pytest.approx(0.4038, abs=1e-3) and hi == pytest.approx(0.5962, abs=1e-3)
    assert stats.binom_greater(60, 100) == pytest.approx(0.0284, abs=1e-3)
    assert stats.binom_greater(0, 0) is None


def test_benjamini_hochberg():
    adj = stats.benjamini_hochberg([0.01, 0.04, None, 0.03, 0.5])
    assert adj[2] is None
    # sorted 0.01, 0.03, 0.04, 0.5 (m = 4): 0.04, min(0.06, 0.0533), 0.0533, 0.5
    assert adj[0] == pytest.approx(0.04)
    assert adj[3] == pytest.approx(0.04 * 4 / 3) and adj[1] == pytest.approx(0.04 * 4 / 3)
    assert adj[4] == pytest.approx(0.5)


def test_required_n():
    # one-sided 5%, power 80%: ((1.645 + 0.842) * 1 / 0.02)^2 ~ 15,460
    assert stats.required_n(0.02, 1.0) == pytest.approx(15457, rel=0.01)
    assert stats.required_n(0.0, 1.0) is None


def test_bootstrap_detects_real_mean_and_not_noise():
    rng = np.random.default_rng(1)
    noise = rng.normal(0, 1, 400)
    noise -= noise.mean()                                   # exactly zero mean
    assert stats.cluster_bootstrap_mean(noise)["p_value"] == 1.0
    real = rng.normal(0.3, 1, 400)
    r = stats.cluster_bootstrap_mean(real)
    assert r["p_value"] < 0.01 and r["lo"] > 0


def test_cluster_bootstrap_is_wider_for_correlated_bets():
    rng = np.random.default_rng(2)
    shocks = rng.normal(0, 1, 50)
    x = np.repeat(shocks, 8) + rng.normal(0, 0.1, 400)      # 8 near-identical bets per game
    g = np.repeat(np.arange(50), 8)
    naive = stats.cluster_bootstrap_mean(x)
    clus = stats.cluster_bootstrap_mean(x, g)
    assert (clus["hi"] - clus["lo"]) > 2 * (naive["hi"] - naive["lo"])


def test_spiegelhalter():
    rng = np.random.default_rng(3)
    p = rng.uniform(0.1, 0.9, 5000)
    y = (rng.random(5000) < p).astype(float)
    assert abs(stats.spiegelhalter_z(p, y)["z"]) < 3
    over = np.clip(p + 0.15 * np.sign(p - 0.5), 0.01, 0.99)        # overconfident forecasts
    assert stats.spiegelhalter_z(over, y)["p_value"] < 1e-4


def test_fit_shrinkage_recovers_beta():
    rng = np.random.default_rng(4)
    m = rng.uniform(0.3, 0.7, 20000)
    truth = m + rng.normal(0, 0.05, m.size)
    p_model = m + (truth - m) / 0.25                        # model exaggerates the true deviation 4x -> beta 0.25
    y = (rng.random(m.size) < np.clip(truth, 0.01, 0.99)).astype(float)
    sh = edge.fit_shrinkage(p_model, m, y)
    assert sh.beta == pytest.approx(0.25, abs=0.05)
    assert sh.beta_lo < sh.beta and sh.se > 0


def test_classify_labels():
    sh = edge.Shrinkage(beta=0.3, se=0.05, n=1000, clusters=500)
    # market 50%, model 70%, price 2.0: p* = 0.56 (EV 12%), p_lo at beta 0.2178 = 0.5436 (EV 8.7%) -> value
    v = edge.classify(0.70, 0.50, 2.0, sh)
    assert v["label"] == "value" and v["ev_adj"] == pytest.approx(0.12) and v["ev_lo"] > 0
    # small disagreement at a vigged price: positive raw EV, no edge after shrinkage
    assert edge.classify(0.55, 0.50, 1.91, sh)["label"] == "no_edge"
    assert edge.classify(0.70, 0.50, 2.0, None)["label"] == "insufficient"
    assert edge.classify(0.70, 0.50, 2.0, edge.Shrinkage(0.3, 0.05, 10, 10))["label"] == "insufficient"
    # model below the market: a smaller beta raises p, the conservative EV must not exceed the central one
    w = edge.classify(0.40, 0.50, 2.6, sh)
    assert w["ev_lo"] <= w["ev_adj"]


def test_classify_with_push():
    sh = edge.Shrinkage(beta=1.0, se=0.0, n=1000, clusters=500)
    v = edge.classify(0.6, 0.5, 2.0, sh, p_push=0.1)
    assert v["p_adj"] == pytest.approx(0.54)
    assert v["ev_adj"] == pytest.approx(0.54 * 2 - 1 + 0.1)


def test_annotate_uses_only_earlier_dates():
    from polypicker.research.edge_eval import annotate
    d0 = date(2026, 1, 1)
    cands = []
    for i in range(400):                                     # 400 settled days, then a test day
        cands.append({"date": d0 + timedelta(days=i), "game_id": i, "side": "home", "q_model": 0.6, "q_market": 0.5,
                      "p_push": 0.0, "dec": 2.0, "y": 1.0 if i % 2 else 0.0, "profit": 0, "result": "win"})
    test_day = d0 + timedelta(days=400)
    cands.append({"date": test_day, "game_id": 999, "side": "home", "q_model": 0.6, "q_market": 0.5, "p_push": 0.0,
                  "dec": 2.0, "y": 1.0, "profit": 1.0, "result": "win"})
    out, path = annotate(cands, fit_side="home")
    last = next(c for c in out if c["game_id"] == 999)
    # beta from 400 coin flips at m = 0.5 is ~0: the test day's own (winning) result must not be in it
    hist = [c for c in cands if c["date"] < test_day]
    expect = edge.fit_shrinkage([c["q_model"] for c in hist], [c["q_market"] for c in hist], [c["y"] for c in hist])
    assert last["beta"] == pytest.approx(expect.beta)
    assert path[0]["n"] >= edge.MIN_FIT


def test_polymarket_quote_and_fee():
    mk = {"bestBid": 0.53, "bestAsk": 0.54, "feesEnabled": True, "feeSchedule": {"rate": 0.05, "exponent": 1}}
    assert home_quote(mk, 0) == {"best_bid": 0.53, "best_ask": 0.54}
    away = home_quote(mk, 1)                                 # home is outcome 1: mirror of outcome 0's book
    assert away["best_bid"] == pytest.approx(0.46) and away["best_ask"] == pytest.approx(0.47)
    assert home_quote({"bestBid": 0.6, "bestAsk": 0.5}, 0) == {"best_bid": None, "best_ask": None}
    assert taker_fee_rate(mk) == 0.05
    assert taker_fee_rate({"feesEnabled": False}) == 0.0
    assert taker_fee_rate({"feesEnabled": True, "feeSchedule": {"rate": 0.05, "exponent": 2}}) is None   # unknown cost
