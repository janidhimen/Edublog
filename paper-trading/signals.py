"""Technical measures on 5-minute bars. Every value at bar t uses bars up to and including t only."""
import numpy as np, pandas as pd

FEATURES = ['rsi', 'macd', 'macd_hist', 'stoch', 'boll', 'adx', 'di_gap', 'atr', 'ema_gap', 'ema50_gap', 'vwap_gap', 'vol_ratio', 'obv',
            'r1', 'r3', 'r6', 'r12', 'day_ret', 'gap', 'range_pos', 'bar', 'm1', 'm3', 'm12', 'rel3', 'rel12']


def wilder(x, n): return x.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
def ema(x, n): return x.ewm(span=n, adjust=False, min_periods=n).mean()


def technicals(b, holds=(1, 3, 6, 12), last=72):
    b = b.sort_values(['day', 'bar']).reset_index(drop=True); c, h, l, o = (b[k].astype('float64') for k in ('close', 'high', 'low', 'open')); v = b.volume
    d = c.diff(); f = pd.DataFrame({'day': b.day, 'bar': b.bar})
    up, dn = wilder(d.clip(lower=0), 14), wilder(-d.clip(upper=0), 14); f['rsi'] = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    m = ema(c, 12) - ema(c, 26); f['macd'] = m / c * 1e4; f['macd_hist'] = (m - ema(m, 9)) / c * 1e4
    hh, ll = h.rolling(14).max(), l.rolling(14).min(); f['stoch'] = 100 * (c - ll) / (hh - ll).replace(0, np.nan)
    f['boll'] = (c - c.rolling(20).mean()) / c.rolling(20).std().replace(0, np.nan)
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1); atr = wilder(tr, 14); f['atr'] = atr / c * 1e4
    uh, dl = h.diff(), -l.diff(); pdi = 100 * wilder(uh.where((uh > dl) & (uh > 0), 0.0), 14) / atr; ndi = 100 * wilder(dl.where((dl > uh) & (dl > 0), 0.0), 14) / atr
    f['di_gap'] = pdi - ndi; f['adx'] = wilder(100 * (pdi - ndi).abs() / (pdi + ndi).replace(0, np.nan), 14)
    f['ema_gap'] = (ema(c, 9) / ema(c, 21) - 1) * 1e4; f['ema50_gap'] = (c / ema(c, 50) - 1) * 1e4
    g = b.groupby('day'); tp = (h + l + c) / 3; vw = (tp * v).groupby(b.day).cumsum() / v.groupby(b.day).cumsum().replace(0, np.nan); f['vwap_gap'] = (c / vw - 1) * 1e4
    f['vol_ratio'] = np.log((v + 1) / (v.groupby(b.bar).transform(lambda x: x.shift().rolling(20, min_periods=5).mean()) + 1)).clip(-5, 5)
    f['obv'] = (np.sign(d) * v).rolling(12).sum() / v.rolling(12).sum().replace(0, np.nan)
    lc = np.log(c)
    for n in (1, 3, 6, 12): f[f'r{n}'] = (lc - lc.shift(n)) * 1e4
    op = g.open.transform('first').astype('float64'); f['day_ret'] = (c / op - 1) * 1e4
    pc = b.groupby('day').close.last().shift(); f['gap'] = (op / b.day.map(pc).astype('float64') - 1) * 1e4
    dh, dlw = g.high.cummax(), g.low.cummin(); f['range_pos'] = (c - dlw) / (dh - dlw).replace(0, np.nan)
    f['close'] = c; f['next_open'] = o.shift(-1).where(b.day.shift(-1) == b.day); f['next_first_close'] = b.first_close.shift(-1).where(b.day.shift(-1) == b.day)
    # Trade result: in at the next bar's opening price, out at the opening price k bars later (never past 15:15 = bar `last`)
    for k in holds:
        out = o.shift(-1 - k).where((b.day.shift(-1 - k) == b.day) & (b.bar.shift(-1 - k) == b.bar + 1 + k) & (b.bar + 1 + k <= last)); f[f'y{k}'] = (out / f.next_open - 1) * 1e4
    f['y1m'] = (f.next_first_close / c - 1) * 1e4
    f.loc[f.gap.abs() > 2500, ['gap']] = np.nan
    return f


def add_market(p):
    """p: all shares stacked, with a 'name' column."""
    k = p.groupby(['day', 'bar'])
    for n in (1, 3, 12): p[f'm{n}'] = k[f'r{n}'].transform('mean')
    for n in (3, 12): p[f'rel{n}'] = p[f'r{n}'] - p[f'm{n}']
    return p


def charges(value=100000., slip=0.0002):
    """Cost of one intraday round trip as a fraction of the trade value."""
    brok = 2 * min(20., .0003 * value); exch = 2 * value * .0000307; sebi = 2 * value * 1e-6
    return (brok + .00025 * value + exch + sebi + .00003 * value + .18 * (brok + exch + sebi)) / value + 2 * slip
