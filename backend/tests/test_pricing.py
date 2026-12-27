"""Pricing maths, each checked against hand-derived values or an identity rather than the reference material."""

import math

import pytest

from polypicker import pricing as px


def test_conversions():
    assert px.american_to_decimal(150) == 2.5
    assert px.american_to_decimal(-200) == 1.5
    assert px.american_to_decimal(100) == 2.0 and px.american_to_decimal(-100) == 2.0
    assert px.american_to_decimal(50) is None and px.american_to_decimal(None) is None   # not American odds
    assert px.decimal_to_american(2.5) == 150 and px.decimal_to_american(1.5) == -200
    assert px.decimal_to_american(1.0) is None
    assert px.implied(4.0) == 0.25 and px.implied(1.0) is None
    for a in (-450, -110, 105, 320):                       # round trip
        assert px.decimal_to_american(px.american_to_decimal(a)) == a


def test_prediction_market_price_with_fee():
    assert px.prediction_market_decimal(0.5) == 2.0
    # Polymarket docs: 100 shares at $0.50, rate 0.05 -> fee $1.25 -> cost $51.25 for $100 payout
    assert px.prediction_market_decimal(0.5, 0.05) == pytest.approx(100 / 51.25)
    assert px.prediction_market_decimal(0.0) is None and px.prediction_market_decimal(1.0) is None


def test_margin_definitions():
    d = [1.909, 1.909]                                     # -110 / -110
    assert px.booksum(d) == pytest.approx(2 / 1.909)
    assert px.overround(d) == pytest.approx(2 / 1.909 - 1)              # ~4.77%
    assert px.margin(d) == pytest.approx(1 - 1.909 / 2)                 # ~4.55%: hold differs from overround
    assert px.booksum([2.0, None]) is None


@pytest.mark.parametrize("method", px.DEVIG_METHODS)
def test_devig_sums_to_one_and_keeps_order(method):
    for d in ([1.5, 2.8], [1.25, 5.5, 11.0], [2.1, 3.4, 3.6], [1.05, 13.0]):
        p = px.devig(d, method)
        if p is None:                                      # additive can go negative on long shots
            assert method == "additive"
            continue
        assert sum(p) == pytest.approx(1, abs=1e-9)
        assert all(0 < x < 1 for x in p)
        assert sorted(range(len(d)), key=lambda i: d[i]) == sorted(range(len(d)), key=lambda i: -p[i])


def test_devig_known_values():
    # proportional: q / S
    assert px.devig([1.5, 2.8], "proportional")[0] == pytest.approx((1 / 1.5) / (1 / 1.5 + 1 / 2.8))
    # additive: q - (S-1)/n
    s = 1 / 1.5 + 1 / 2.8
    assert px.devig([1.5, 2.8], "additive")[0] == pytest.approx(1 / 1.5 - (s - 1) / 2)
    # power: p_i = q_i^k
    p = px.devig([1.5, 2.8], "power")
    k = math.log(p[0]) / math.log(1 / 1.5)
    assert p[1] == pytest.approx((1 / 2.8) ** k)


def test_shin_equals_additive_in_two_way_markets():
    # known identity: with two outcomes Shin's z solves to the same probabilities as the additive method
    for d in ([1.5, 2.8], [1.2, 4.6], [1.95, 1.95]):
        assert px.devig(d, "shin") == pytest.approx(px.devig(d, "additive"), abs=1e-9)


def test_margin_methods_shift_toward_favourite():
    # FLB-aware methods give the long shot less than proportional does
    d = [1.25, 5.5, 11.0]
    prop = px.devig(d, "proportional")
    for m in ("power", "shin", "odds_ratio"):
        assert px.devig(d, m)[2] < prop[2]
        assert px.devig(d, m)[0] > prop[0]


def test_no_margin_market_is_just_normalised():
    assert px.devig([2.0, 2.0], "shin") == [0.5, 0.5]
    best = [2.1, 2.05]                                     # booksum < 1 (best prices across books)
    assert px.devig(best, "power") == pytest.approx(px.devig(best, "proportional"))


def test_ev_edge_kelly():
    assert px.expected_value(0.55, 2.0) == pytest.approx(0.10)            # p d - 1
    assert px.expected_value(0.5, 2.0, p_push=0.1) == pytest.approx(0.5 * 2 - 1 + 0.1)
    assert px.probability_edge(0.55, 2.0) == pytest.approx(0.05)
    assert px.expected_value(0.55, 2.0) == pytest.approx(2.0 * px.probability_edge(0.55, 2.0))   # EV = d * edge
    assert px.kelly_fraction(0.55, 2.0) == pytest.approx((0.55 * 2 - 1) / (2 - 1))
    assert px.kelly_fraction(0.40, 2.0) == 0.0
    # pushes: f = (b p - q) / b with q = 1 - p - push
    assert px.kelly_fraction(0.5, 2.1, 0.1) == pytest.approx((1.1 * 0.5 - 0.4) / 1.1)
    assert px.settle_profit(True, 2.5) == 1.5 and px.settle_profit(False, 2.5) == -1 and px.settle_profit(None, 2.5) == 0


def test_kelly_maximises_expected_log_growth():
    p, d = 0.55, 2.1
    g = lambda f: p * math.log(1 + f * (d - 1)) + (1 - p) * math.log(1 - f)  # noqa: E731
    f_star = px.kelly_fraction(p, d)
    assert g(f_star) > g(f_star - 0.01) and g(f_star) > g(f_star + 0.01)


def test_arbitrage():
    a = px.arbitrage([2.1, 2.1])
    assert a["is_arb"] and a["A"] == pytest.approx(2 / 2.1) and a["return"] == pytest.approx(2.1 / 2 - 1)
    # equal-profit stakes: stake_i * d_i is the same for every outcome
    assert px.arbitrage([1.6, 3.0])["is_arb"]                 # 0.625 + 0.333 < 1
    assert not px.arbitrage([1.5, 2.8])["is_arb"]             # 0.667 + 0.357 > 1
    arb = px.arbitrage([1.7, 2.7, 9.0])
    assert {round(st * d, 9) for st, d in zip(arb["stakes"], [1.7, 2.7, 9.0], strict=True)} == {round(1 / arb["A"], 9)}


def test_middle_window():
    assert px.middle(220.5, 223.5)["both_win"] == (221, 223)
    assert px.middle(221, 222)["both_win"] is None        # 221 pushes the over, 222 pushes the under
    assert px.middle(224.5, 220.5) is None


def test_parlay_margin_compounds():
    m, n = 0.045, 4
    d, p = [1.8] * n, [(1 - m) / 1.8] * n                  # every leg p d = 1 - m
    assert px.parlay_margin(d, p) == pytest.approx(1 - (1 - m) ** n)
    assert px.parlay_margin_joint(d, math.prod(p)) == pytest.approx(px.parlay_margin(d, p))
    assert px.parlay_decimal([2.0, 1.5]) == 3.0


def test_clv():
    c = px.clv(2.10, 1.95, p_entry=0.476, p_close=0.505)
    assert c["price"] == pytest.approx(2.10 / 1.95 - 1)
    assert c["prob"] == pytest.approx(0.029)
    assert c["ev_at_close"] == pytest.approx(2.10 * 0.505 - 1)
    assert px.clv(None, 1.9)["price"] is None
