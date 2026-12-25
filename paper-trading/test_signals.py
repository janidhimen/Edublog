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


def test_15min_no_peeking_and_breakout():
    import patterns15 as p15
    b = p15.to15(fake()); f = p15.candles(b, technicals(b, (1, 2, 4), 24))
    for cut in (130, 171, 222):
        g = p15.candles(b.iloc[:cut + 1], technicals(b.iloc[:cut + 1], (1, 2, 4), 24)); np.testing.assert_array_equal(g[p15.PAT].iloc[-1], f[p15.PAT].iloc[cut])
    assert (f.orb != 0).groupby(f.day).sum().max() == 1 and (f.orb[f.bar == 0] == 0).all()
    i = 4 * 25 + 10; assert np.isclose(f.yeod[i], (b.open[4 * 25 + 24] / b.open[i + 1] - 1) * 1e4)


def test_longer_candles():
    import patterns15 as p15
    b = fake()
    for size, last in ((30, 12), (60, 6)):
        q = p15.to15(b, size); d = b[b.day == b.day.iloc[-1]]; e = q[q.day == b.day.iloc[-1]]; n = size // 5
        assert e.bar.max() == last and np.isclose(e.open.iloc[1], d.open.iloc[n]) and np.isclose(e.close.iloc[0], d.close.iloc[n - 1]) and np.isclose(e.high.iloc[0], d.high.iloc[:n].max())
        assert np.isclose(e.open.iloc[last], d.open.iloc[72])  # the exit price is the 15:15 opening price
