"""python study.py build|dev|test BARS_FOLDER WORK_FOLDER   (test is meant to be run once, after dev has fixed the settings)"""
import sys, json, pathlib, re, numpy as np, pandas as pd, lightgbm as lgb
from concurrent.futures import ProcessPoolExecutor
from signals import *
H = [1, 3, 6, 12]; COST = charges() * 1e4


def one(f): return technicals(pd.read_parquet(f)).assign(name=f.stem)


def build(bars, work):
    v = {}
    for f in bars.glob('*.parquet'):
        if f.stem.startswith('NIFTY'): continue
        b = pd.read_parquet(f, columns=['day', 'close', 'volume']); b = b[b.day.dt.year == 2015]
        if b.day.nunique() > 200: v[f.stem] = float((b.close * b.volume).sum())
    top = sorted(v, key=v.get, reverse=True)[:50]
    with ProcessPoolExecutor(4) as ex: p = pd.concat(list(ex.map(one, [bars / f'{n}.parquet' for n in top])), ignore_index=True)
    p['name'] = p.name.astype('category'); p = add_market(p); fl = [c for c in p if p[c].dtype == 'float64' and c not in ('close', 'next_open', 'next_first_close')]; p[fl] = p[fl].astype('float32')
    p.to_parquet(work / 'panel.parquet'); print(len(p), 'rows', len(top), 'shares:', ' '.join(top))


def load(work, a, b):
    p = pd.read_parquet(work / 'panel.parquet', filters=[('day', '>=', pd.Timestamp(f'{a}-01-01')), ('day', '<', pd.Timestamp(f'{b + 1}-01-01'))])
    return p[(p.bar >= 2) & (p.bar <= 70)]


def rules(p):
    """Textbook signals: +1 buy, -1 sell short, on the bar where the condition first appears."""
    g = p.groupby('name', observed=True); prev = lambda c: g[c].shift()
    x = lambda up, dn: np.where(up, 1, np.where(dn, -1, 0))
    return {'RSI 30/70 reversal': x((p.rsi > 30) & (prev('rsi') <= 30), (p.rsi < 70) & (prev('rsi') >= 70)),
            'MACD crossover': x((p.macd_hist > 0) & (prev('macd_hist') <= 0), (p.macd_hist < 0) & (prev('macd_hist') >= 0)),
            'Bollinger band touch': x((p.boll < -2) & (prev('boll') >= -2), (p.boll > 2) & (prev('boll') <= 2)),
            'EMA 9/21 crossover': x((p.ema_gap > 0) & (prev('ema_gap') <= 0), (p.ema_gap < 0) & (prev('ema_gap') >= 0)),
            'RSI + MACD + ADX together': x((p.rsi > 55) & (p.macd_hist > 0) & (p.adx > 25) & (prev('macd_hist') <= 0), (p.rsi < 45) & (p.macd_hist < 0) & (p.adx > 25) & (prev('macd_hist') >= 0))}


def score(day, side, y):
    """Average result per trade in hundredths of a percent, before and after costs; t-value from daily averages."""
    k = (side != 0) & np.isfinite(y); r = pd.Series(side[k] * y[k]); d = r.groupby(np.asarray(day)[k]).mean()
    if len(r) < 200: return None
    return dict(trades=int(len(r)), right=round(float((r > 0).mean() * 100), 1), before=round(float(r.mean()), 2), after=round(float(r.mean() - COST), 2), t_before=round(float(d.mean() / d.std() * len(d) ** .5), 1))


def dev(work):
    tr, va = load(work, 2015, 2020), load(work, 2021, 2023); out = {'cost': COST, 'rules': {}, 'model': {}}; rng = np.random.default_rng(1)
    for n, s in rules(va).items(): out['rules'][n] = {h * 5: score(va.day, s, va[f'y{h}'].to_numpy()) for h in H}
    for t in ['y1m'] + [f'y{h}' for h in H]:
        k = tr[t].notna().to_numpy(); i = rng.choice(np.flatnonzero(k), min(2_000_000, k.sum()), replace=False); X, y = tr[FEATURES].iloc[i], tr[t].iloc[i].clip(-100, 100)
        m = lgb.train(dict(objective='l2', learning_rate=.05, num_leaves=63, min_data_in_leaf=2000, feature_fraction=.7, bagging_fraction=.7, bagging_freq=1, lambda_l2=10, num_threads=4, seed=1, verbose=-1), lgb.Dataset(X, y), 200)
        m.save_model(str(work / f'{t}.txt')); q = m.predict(va[FEATURES]); r = va[t].to_numpy(); ok = np.isfinite(r); o = {}
        o['direction_right_%'] = round(float((np.sign(q[ok]) == np.sign(r[ok]))[r[ok] != 0].mean() * 100), 2); o['correlation'] = round(float(np.corrcoef(q[ok], np.clip(r[ok], -100, 100))[0, 1]), 4)
        o['r2_of_price_%'] = None
        for pct in (10, 1, .1, .02):
            c = float(np.quantile(np.abs(q[ok]), 1 - pct / 100)); o[f'strongest {pct}%'] = dict(cut=c, **(score(va.day, np.where(q > c, 1, np.where(q < -c, -1, 0)), r) or {}))
        o['top_measures'] = [FEATURES[j] for j in np.argsort(-m.feature_importance('gain'))[:6]]; out['model'][t] = o; print(t, json.dumps(o), flush=True)
    # How misleading "price accuracy" is: guess that the price does not change
    k = va.next_first_close.notna(); e = va.next_first_close[k] - va.close[k]; out['naive_mape_%'] = round(float((e.abs() / va.close[k]).mean() * 100), 4)
    z = [(np.corrcoef(g.close, g.next_first_close)[0, 1]) ** 2 for _, g in va[k].groupby('name', observed=True)]; out['naive_r2'] = round(float(np.median(z)), 5)
    (work / 'dev.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: v for k, v in out.items() if k != 'model'}))


if __name__ == '__main__':
    stage, *a = sys.argv[1:]; a = [pathlib.Path(x) for x in a]
    build(*a) if stage == 'build' else dev(a[1])
