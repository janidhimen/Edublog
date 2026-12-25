"""Exact calculations for the paper's numerical topics, so the AI never does arithmetic by itself.

Rates are percentages (12 means 12%). Every function returns rounded values with the method used.
"""
import math


def _check(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def _r(value: float) -> float:
    return round(value, 4)


def risk_return(returns: list[float], probabilities: list[float] | None = None, sample: bool = False) -> dict:
    _check(len(returns) >= 2, "Give at least two returns")
    if probabilities:
        _check(not sample, "The sample (n-1) formula does not apply to probabilities")
        _check(len(probabilities) == len(returns), "Give one probability for each return")
        _check(min(probabilities) >= 0 and abs(sum(probabilities) - 1) < 1e-6, "Probabilities must add up to 1")
        mean = sum(p * x for p, x in zip(probabilities, returns))
        variance = sum(p * (x - mean) ** 2 for p, x in zip(probabilities, returns))
        method = "probability-weighted"
    else:
        n = len(returns)
        mean = sum(returns) / n
        variance = sum((x - mean) ** 2 for x in returns) / (n - 1 if sample else n)
        method = "sample variance, divided by n-1" if sample else "population variance, divided by n"
    return {"expected_return": _r(mean), "variance": _r(variance),
            "standard_deviation": _r(math.sqrt(variance)), "method": method}


def two_asset_portfolio(weight_a: float, return_a: float, return_b: float,
                        sd_a: float, sd_b: float, correlation: float) -> dict:
    """weight_a is a fraction: 0.6 means 60%."""
    _check(0 <= weight_a <= 1, "Weight must be between 0 and 1")
    _check(-1 <= correlation <= 1, "Correlation must be between -1 and 1")
    _check(sd_a >= 0 and sd_b >= 0, "Standard deviation cannot be negative")
    w, v, cov = weight_a, 1 - weight_a, correlation * sd_a * sd_b
    variance = max(0.0, w**2 * sd_a**2 + v**2 * sd_b**2 + 2 * w * v * cov)
    out = {"portfolio_return": _r(w * return_a + v * return_b), "covariance": _r(cov),
           "variance": _r(variance), "standard_deviation": _r(math.sqrt(variance)),
           "weighted_average_sd": _r(w * sd_a + v * sd_b)}
    spread = sd_a**2 + sd_b**2 - 2 * cov
    if spread > 1e-12:
        out["minimum_variance_weight_a"] = _r(min(1.0, max(0.0, (sd_b**2 - cov) / spread)))
        out["note"] = "Minimum-variance weight assumes no short selling"
    return out


def capm(risk_free: float, beta: float, market_return: float, expected_return: float | None = None) -> dict:
    required = risk_free + beta * (market_return - risk_free)
    out = {"required_return": _r(required), "market_risk_premium": _r(market_return - risk_free)}
    if expected_return is not None:
        alpha = expected_return - required
        out["alpha"] = _r(alpha)
        out["verdict"] = ("fairly priced" if abs(alpha) < 1e-9 else
                          "underpriced (plots above the SML)" if alpha > 0 else "overpriced (plots below the SML)")
    return out


def single_index(security_returns: list[float], market_returns: list[float]) -> dict:
    n = len(security_returns)
    _check(n >= 3 and n == len(market_returns), "Give the same number of returns for both, at least three")
    ms, mm = sum(security_returns) / n, sum(market_returns) / n
    cov = sum((s - ms) * (m - mm) for s, m in zip(security_returns, market_returns)) / n
    var_m = sum((m - mm) ** 2 for m in market_returns) / n
    var_s = sum((s - ms) ** 2 for s in security_returns) / n
    _check(var_m > 0, "Market returns do not vary")
    beta = cov / var_m
    return {"mean_security": _r(ms), "mean_market": _r(mm), "covariance": _r(cov), "beta": _r(beta),
            "alpha": _r(ms - beta * mm), "market_variance": _r(var_m), "total_variance": _r(var_s),
            "systematic_variance": _r(beta**2 * var_m),
            "unsystematic_variance": _r(max(0.0, var_s - beta**2 * var_m)),
            "method": "population formulas, divided by n"}


def performance(portfolio_return: float, risk_free: float, market_return: float,
                standard_deviation: float, beta: float) -> dict:
    _check(standard_deviation > 0 and beta != 0, "Standard deviation must be positive and beta not zero")
    excess = portfolio_return - risk_free
    return {"sharpe_ratio": _r(excess / standard_deviation), "treynor_ratio": _r(excess / beta),
            "jensen_alpha": _r(excess - beta * (market_return - risk_free))}


def mutual_fund_nav(total_assets: float, liabilities: float, units: float,
                    entry_load: float = 0, exit_load: float = 0) -> dict:
    _check(units > 0, "Units must be more than zero")
    _check(0 <= entry_load < 100 and 0 <= exit_load < 100, "Loads must be between 0 and 100 percent")
    nav = (total_assets - liabilities) / units
    return {"nav": _r(nav), "purchase_price": _r(nav * (1 + entry_load / 100)),
            "redemption_price": _r(nav * (1 - exit_load / 100)), "method": "loads applied to NAV"}


def sip_value(monthly_amount: float, annual_return: float, months: int) -> dict:
    _check(monthly_amount > 0 and 0 < months <= 1200 and annual_return > -100, "Check the SIP inputs")
    i = annual_return / 1200
    value = monthly_amount * (months if i == 0 else ((1 + i) ** months - 1) / i * (1 + i))
    return {"invested": round(monthly_amount * months, 2), "future_value": round(value, 2),
            "gain": round(value - monthly_amount * months, 2),
            "method": "instalments at the start of each month, monthly rate = annual rate / 12"}


def rsi(closing_prices: list[float], period: int = 14) -> dict:
    _check(period >= 2 and len(closing_prices) > period, "Give at least one more price than the period")
    moves = [b - a for a, b in zip(closing_prices, closing_prices[1:])]
    gain = sum(max(m, 0) for m in moves[:period]) / period
    loss = sum(max(-m, 0) for m in moves[:period]) / period
    for m in moves[period:]:
        gain = (gain * (period - 1) + max(m, 0)) / period
        loss = (loss * (period - 1) + max(-m, 0)) / period
    value = 50.0 if gain == loss == 0 else 100.0 if loss == 0 else 100 - 100 / (1 + gain / loss)
    return {"average_gain": _r(gain), "average_loss": _r(loss), "rsi": round(value, 2),
            "method": "Wilder: simple average first, then smoothed"}


def macd(closing_prices: list[float], fast: int = 12, slow: int = 26, signal: int = 9) -> dict:
    _check(1 <= fast < slow and signal >= 1, "The fast period must be shorter than the slow period")
    _check(len(closing_prices) >= slow + signal - 1, f"Give at least {slow + signal - 1} closing prices")

    def ema(values: list[float], n: int) -> list[float]:
        out = [sum(values[:n]) / n]
        for x in values[n:]:
            out.append(out[-1] + (x - out[-1]) * 2 / (n + 1))
        return out

    quick, slow_line = ema(closing_prices, fast), ema(closing_prices, slow)
    line = [a - b for a, b in zip(quick[slow - fast:], slow_line)]
    sig = ema(line, signal)[-1]
    return {"macd": _r(line[-1]), "signal": _r(sig), "histogram": _r(line[-1] - sig),
            "method": "EMAs seeded with a simple average"}
