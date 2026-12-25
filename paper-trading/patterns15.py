"""python patterns15.py build|dev|test BARS_FOLDER WORK_FOLDER [15|30|60]   Candles of that many minutes, chart patterns and a model."""
import sys, json, pathlib, numpy as np, pandas as pd, lightgbm as lgb
from concurrent.futures import ProcessPoolExecutor
from signals import *
from study import score, rules
import account
SIZE = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4].isdigit() else 15
HOLD = {15: [1, 2, 4, 'eod'], 30: [1, 2, 4, 'eod'], 60: [1, 2, 'eod']}[SIZE]; LAST = 360 // SIZE  # LAST = the candle that opens at 15:15
PAT = ['bull_engulf', 'bear_engulf', 'hammer', 'shooting_star', 'doji', 'morning_star', 'evening_star', 'inside_up', 'inside_down', 'three_up', 'three_down', 'orb']


def to15(b, size=None):
    b = b.assign(q=b.bar // ((size or SIZE) // 5))
    return b.groupby(['day', 'q']).agg(open=('open', 'first'), high=('high', 'max'), low=('low', 'min'), close=('close', 'last'), volume=('volume', 'sum'), first_close=('first_close', 'first')).reset_index().rename(columns={'q': 'bar'})


def candles(b, f):
    """Patterns use candles of the same day only. Trend = move over the previous 4 candles."""
    o, h, l, c = (b[k].astype('float64') for k in ('open', 'high', 'low', 'close')); same = lambda n: b.day.shift(n) == b.day
    body = c - o; rng = (h - l).replace(0, np.nan); size = body.abs() / rng; avg = body.abs().rolling(20).mean(); up = h - np.maximum(o, c); dn = np.minimum(o, c) - l
    tr = (c.shift(1) / c.shift(5) - 1); fall, rise = tr < -.002, tr > .002; P = {}
    P['bull_engulf'] = same(1) & (body.shift() < 0) & (body > 0) & (c >= o.shift()) & (o <= c.shift()) & (body.abs() > avg) & fall
    P['bear_engulf'] = same(1) & (body.shift() > 0) & (body < 0) & (c <= o.shift()) & (o >= c.shift()) & (body.abs() > avg) & rise
    P['hammer'] = (dn > 2 * body.abs()) & (up < .3 * dn) & (size > .05) & fall; P['shooting_star'] = (up > 2 * body.abs()) & (dn < .3 * up) & (size > .05) & rise
    P['doji'] = size < .05; big = body.abs() > avg
    P['morning_star'] = same(2) & (body.shift(2) < 0) & big.shift(2, fill_value=False) & (body.shift().abs() < .5 * avg) & (body > 0) & (c > (o.shift(2) + c.shift(2)) / 2)
    P['evening_star'] = same(2) & (body.shift(2) > 0) & big.shift(2, fill_value=False) & (body.shift().abs() < .5 * avg) & (body < 0) & (c < (o.shift(2) + c.shift(2)) / 2)
    ins = same(2) & (h.shift() < h.shift(2)) & (l.shift() > l.shift(2)); P['inside_up'] = ins & (c > h.shift(2)); P['inside_down'] = ins & (c < l.shift(2))
    P['three_up'] = same(2) & (body > 0) & (body.shift() > 0) & (body.shift(2) > 0) & (c > c.shift()) & (c.shift() > c.shift(2)) & (size > .5) & (size.shift() > .5) & (size.shift(2) > .5)
    P['three_down'] = same(2) & (body < 0) & (body.shift() < 0) & (body.shift(2) < 0) & (c < c.shift()) & (c.shift() < c.shift(2)) & (size > .5) & (size.shift() > .5) & (size.shift(2) > .5)
    for k, v in P.items(): f[k] = v.astype('int8')
    g = b.groupby('day'); fh, fl = g.high.transform('first'), g.low.transform('first'); s = pd.Series(np.where(b.bar == 0, 0, np.where(c > fh, 1, np.where(c < fl, -1, 0))), index=b.index)
    f['orb'] = s.where((s != 0) & (s.ne(0).groupby(b.day).cumsum() == 1), 0).astype('int8')
    end = o.where(b.bar == LAST).groupby(b.day).transform('max'); f['yeod'] = ((end / f.next_open - 1) * 1e4).where(b.bar + 1 < LAST)
    return f


def one(f):
    b = to15(pd.read_parquet(f)).sort_values(['day', 'bar']).reset_index(drop=True)
    return candles(b, technicals(b, tuple(h for h in HOLD if h != 'eod'), LAST)).assign(name=f.stem)


def build(bars, work):
    A = sorted(pd.read_parquet(work / 'panel.parquet', columns=['name']).name.astype(str).unique()); B = []
    for f in sorted(bars.glob('*.parquet')):
        if f.stem.startswith('NIFTY') or f.stem in A or f.stem == 'LTM': continue
        if pd.read_parquet(f, columns=['day']).day.min() < pd.Timestamp('2017-02-01'): B.append(f.stem)
    for tag, names in (('A', A), ('B', B)):
        with ProcessPoolExecutor(4) as ex: p = pd.concat(list(ex.map(one, [bars / f'{n}.parquet' for n in names])), ignore_index=True)
        p['name'] = p.name.astype('category'); p = add_market(p); p.to_parquet(work / f'p{SIZE}{tag}.parquet'); print(tag, len(names), len(p), ' '.join(names))


def load(work, tag, a, b):
    p = pd.read_parquet(work / f'p{SIZE}{tag}.parquet', filters=[('day', '>=', pd.Timestamp(f'{a}-01-01')), ('day', '<', pd.Timestamp(f'{b + 1}-01-01'))]); return p[p.bar <= LAST - 2]


def sides(p):
    d = {n: p[a].to_numpy().astype(int) - p[b].to_numpy() for n, a, b in [('Engulfing', 'bull_engulf', 'bear_engulf'), ('Hammer / shooting star', 'hammer', 'shooting_star'), ('Morning / evening star', 'morning_star', 'evening_star'), ('Inside bar breakout', 'inside_up', 'inside_down'), ('Three soldiers / crows', 'three_up', 'three_down')]}
    return d | {'Opening range breakout': p.orb.to_numpy()} | rules(p)


def acct(p, side_or_pred, cut, h, days):
    q = p.assign(yx=p[f'y{h}']).rename(columns={'yx': 'y99'}); t = run(q, np.asarray(side_or_pred, float), cut, h); return account.summary(t, days) if len(t) > 30 else None


def run(p, pred, cut, h):
    """Same account as account.py, with an exit at 15:15 for 'eod'."""
    y = p[f'y{h}'].to_numpy(); k = np.isfinite(y) & (np.abs(pred) > cut); s = pd.DataFrame(dict(day=p.day.to_numpy()[k], bar=p.bar.to_numpy()[k].astype(int), name=p.name.astype(str).to_numpy()[k], pred=pred[k], y=y[k], vol=-p.vol_ratio.fillna(0).to_numpy()[k]))
    s['st'] = -s.pred.abs(); s = s.sort_values(['day', 'bar', 'st', 'vol']); cost = charges() * 1e4; out = []; today = None
    for r in s.itertuples():
        if r.day != today: today, busy = r.day, {}
        busy = {n: e for n, e in busy.items() if e > r.bar + 1}
        if r.name in busy or len(busy) >= 10: continue
        busy[r.name] = LAST if h == 'eod' else r.bar + 1 + h; sd = 1 if r.pred > 0 else -1; out.append((r.day, r.name, sd * r.y, sd * r.y - cost))
    t = pd.DataFrame(out, columns=['day', 'name', 'gross', 'net']); t['rupees'] = t.net * 10; return t


def dev(work):
    tr, va = load(work, 'A', 2015, 2020), load(work, 'A', 2021, 2023); days = pd.DatetimeIndex(sorted(va.day.unique())); X = FEATURES + PAT; rows = []
    for n, s in sides(va).items():
        for h in HOLD: rows.append(dict(kind=n, hold=h, cut=.5, all=score(va.day, s, va[f'y{h}'].to_numpy()), acct=acct(va, s, .5, h, days)))
    for h in HOLD:
        k = tr[f'y{h}'].notna(); m = lgb.train(dict(objective='l2', learning_rate=.04, num_leaves=31, min_data_in_leaf=2000, feature_fraction=.7, bagging_fraction=.7, bagging_freq=1, lambda_l2=10, num_threads=4, seed=1, verbose=-1), lgb.Dataset(tr.loc[k, X], tr.loc[k, f'y{h}'].clip(-150, 150)), 200); m.save_model(str(work / f'm{SIZE}_{h}.txt'))
        q = m.predict(va[X]); r = va[f'y{h}'].to_numpy(); ok = np.isfinite(r) & (r != 0)
        for pct in (1, .1): c = float(np.quantile(np.abs(q[ok]), 1 - pct / 100)); rows.append(dict(kind=f'Model, strongest {pct}%', hold=h, cut=c, right_direction=round(float((np.sign(q[ok]) == np.sign(r[ok])).mean() * 100), 2), all=score(va.day, np.where(q > c, 1, np.where(q < -c, -1, 0)), r), acct=acct(va, q, c, h, days)))
    best = max((r for r in rows if r['acct']), key=lambda r: r['acct']['t']); (work / f'dev{SIZE}.json').write_text(json.dumps(dict(best=best, rows=rows), indent=1))
    for r in rows: print(r['kind'], r['hold'], r.get('right_direction', ''), {k: r['all'][k] for k in ('trades', 'right', 'before', 'after', 't_before')} if r['all'] else None, {k: r['acct'][k] for k in ('profit', 't', 'by_year')} if r['acct'] else None)
    print('CHOSEN', best['kind'], best['hold'], best['cut'], best['acct'])


def test(work):
    assert not (work / f'final{SIZE}.json').exists(), 'Already run.'; dv = json.loads((work / f'dev{SIZE}.json').read_text()); out = {}
    for tag in 'AB':
        p = load(work, tag, 2024, 2026); days = pd.DatetimeIndex(sorted(p.day.unique())); S = sides(p); o = {}
        for r in dv['rows']:
            h = r['hold']; s = S[r['kind']] if r['kind'] in S else lgb.Booster(model_file=str(work / f'm{SIZE}_{h}.txt')).predict(p[FEATURES + PAT], num_threads=4); sd = np.where(s > r['cut'], 1, np.where(s < -r['cut'], -1, 0))
            o[f"{r['kind']} | {h}"] = dict(all=score(p.day, sd, p[f'y{h}'].to_numpy()), acct=acct(p, s, r['cut'], h, days))
        out[tag] = o
    b = dv['best']; out['chosen'] = f"{b['kind']} | {b['hold']}"; (work / f'final{SIZE}.json').write_text(json.dumps(out, indent=1))
    for tag in 'AB':
        print(tag, 'CHOSEN', out['chosen'], out[tag][out['chosen']]); z = {k: v for k, v in out[tag].items() if v['acct']}
        for k, v in z.items(): print(' ', k, v['all'] and (v['all']['trades'], v['all']['right'], v['all']['before'], v['all']['after']), v['acct']['profit'], v['acct']['t'])


if __name__ == '__main__':
    st, *a = sys.argv[1:]; a = [pathlib.Path(x) for x in a[:2]]; build(*a) if st == 'build' else globals()[st](a[1])
