import numpy as np, pandas as pd
from signals import *


def fake(days=12):
    r = np.random.default_rng(3); n = days * 75; c = 100 * np.exp(np.cumsum(r.normal(0, .001, n))); o = c * (1 + r.normal(0, .0003, n))
    d = pd.bdate_range('2024-01-01', periods=days).repeat(75)
    return pd.DataFrame(dict(day=d, bar=np.tile(np.arange(75), days), open=o, high=np.maximum(o, c) * 1.0004, low=np.minimum(o, c) * .9996, close=c, volume=r.integers(1, 9999, n).astype(float), first_close=c, n=5))


def test_no_peeking():
    b = fake(); full = technicals(b); own = [x for x in FEATURES if not x.startswith(('m1', 'm3', 'rel'))]
    for cut in (400, 517, 640):
        np.testing.assert_allclose(technicals(b.iloc[:cut + 1])[own].iloc[-1].astype(float), full[own].iloc[cut].astype(float), rtol=1e-9)


def test_trade_timing():
    b = fake(); f = technicals(b); i = 3 * 75 + 20
    assert np.isclose(f.y3[i], (b.open[i + 4] / b.open[i + 1] - 1) * 1e4) and np.isnan(f.y12[4 * 75 + 60 + 0]) and np.isnan(f.y1[4 * 75 + 74])


def test_charges(): assert .00080 < charges(slip=0) < .00086


def test_rsi_textbook():
    c = pd.Series([1.] * 20 + [2.]); d = c.diff(); assert wilder(d.clip(lower=0), 14).iloc[-1] > 0
