"""Calculators compared with answers printed in published teaching material."""
import pytest

from app import calc


def test_openstax_performance_example():
    # OpenStax, Principles of Finance, section 15.4 (McKinley): Sharpe 0.65, Treynor 0.14, alpha 6.2%
    r = calc.performance(portfolio_return=20, risk_free=3, market_return=12, standard_deviation=26, beta=1.2)
    assert round(r["sharpe_ratio"], 2) == 0.65
    assert round(r["treynor_ratio"] / 100, 2) == 0.14  # the book writes returns as decimals
    assert r["jensen_alpha"] == 6.2
    assert calc.capm(3, 1.2, 12, 20)["alpha"] == 6.2


@pytest.mark.parametrize("correlation, stock_weight", [(0.15, 0.1753), (0, 0.2153), (-1, 0.3438)])
def test_minimum_variance_example(correlation, stock_weight):
    # Course handout (scribd.com/document/86218873): stocks 15%/21%, bonds 6%/11%
    r = calc.two_asset_portfolio(0.5, 15, 6, 21, 11, correlation)
    assert r["minimum_variance_weight_a"] == pytest.approx(stock_weight, abs=1e-4)
