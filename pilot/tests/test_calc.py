import pytest

from app import calc


def test_probability_risk_return():
    r = calc.risk_return([10, 20, 30], [0.25, 0.5, 0.25])
    assert (r["expected_return"], r["variance"]) == (20, 50)
    assert calc.risk_return([10, 20])["variance"] == 25
    assert calc.risk_return([10, 20], sample=True)["variance"] == 50


def test_portfolio():
    r = calc.two_asset_portfolio(0.5, 10, 20, 10, 20, -1)
    assert (r["portfolio_return"], r["standard_deviation"]) == (15, 5)
    assert r["minimum_variance_weight_a"] == pytest.approx(0.6667)
    assert calc.two_asset_portfolio(0.5, 10, 20, 10, 20, 1)["standard_deviation"] == 15


def test_capm():
    assert calc.capm(6, 1.2, 14)["required_return"] == 15.6
    assert calc.capm(6, 1.2, 14, 17)["verdict"].startswith("underpriced")
    assert calc.capm(6, 1.2, 14, 15.6)["verdict"] == "fairly priced"


def test_single_index_splits_risk():
    r = calc.single_index([5, 9, 13], [2, 4, 6])
    assert (r["beta"], r["alpha"], r["unsystematic_variance"]) == (2, 1, 0)
    noisy = calc.single_index([4, 10, 7, 15], [3, 6, 5, 8])
    assert noisy["systematic_variance"] + noisy["unsystematic_variance"] == pytest.approx(noisy["total_variance"], abs=1e-3)


def test_performance_nav_sip():
    assert calc.performance(16, 6, 12, 20, 1.25) == {"sharpe_ratio": 0.5, "treynor_ratio": 8, "jensen_alpha": 2.5}
    n = calc.mutual_fund_nav(1050, 50, 50, 2, 1)
    assert (n["nav"], n["purchase_price"], n["redemption_price"]) == (20, 20.4, 19.8)
    assert calc.sip_value(1000, 12, 12)["future_value"] == pytest.approx(12809.33, abs=0.01)
    assert calc.sip_value(1000, 0, 12)["gain"] == 0


def test_indicators():
    assert calc.rsi(list(range(1, 17)))["rsi"] == 100
    assert calc.rsi([5] * 16)["rsi"] == 50
    assert calc.rsi([10, 12, 11, 13], 2)["rsi"] == pytest.approx(85.71)  # gains 1.5, losses 0.25
    assert calc.macd([50.0] * 40)["macd"] == 0
    r = calc.macd([float(x) for x in range(1, 41)])
    assert r["macd"] == 7 and r["histogram"] == 0  # a straight line lags by (26-12)/2


@pytest.mark.parametrize("call", [
    lambda: calc.risk_return([1, 2], [0.5, 0.6]), lambda: calc.two_asset_portfolio(60, 1, 2, 3, 4, 0),
    lambda: calc.performance(1, 1, 1, 0, 1), lambda: calc.mutual_fund_nav(1, 1, 0), lambda: calc.macd([1.0] * 5)])
def test_bad_inputs_are_refused(call):
    with pytest.raises(ValueError):
        call()
