"""python sameday.py build|dev BARS_OLD BARS_NEW WORK   Track 1: own indicators, long best / short worst until 15:15."""
import sys, json, pathlib, numpy as np, pandas as pd, lightgbm as lgb
from swing import nw
from signals import charges
T = [12, 24, 36, 48, 60]; COST = charges()  # candles finished by 10:15, 11:15, ... 14:15


def build(old, new, work):
    G = json.loads((work.parent / 'up/groups.json').read_text()); R = []
    names = {n: ([old / f'{n}.parquet', new / f'{n}.parquet'] if n in G['A'] + G['B'] else [new / f'{n}.parquet']) for g in 'ABC' for n in G[g]}; D = {}
    for n, fs in names.items():
        p = [pd.read_parquet(f, columns=['day', 'bar', 'open', 'close', 'high', 'low', 'volume']) for f in fs if f.exists()]
        if len(p) == 2: p[1] = p[1][p[1].day > p[0].day.max()]
        b = pd.concat(p); D[n] = {k: b.pivot_table(index='day', columns='bar', values=k).reindex(columns=range(75)).astype('float32') for k in ('open', 'close', 'volume')}
    days = pd.DatetimeIndex(sorted(set().union(*[x['close'].index for x in D.values()]))); N = list(D); A = {k: np.stack([D[n][k].reindex(days).to_numpy() for n in N], 2) for k in ('open', 'close', 'volume')}; del D
    o, c, v = A['open'], A['close'], np.nan_to_num(A['volume']); c = np.where(np.isfinite(c), c, np.nan); pc = np.vstack([np.full((1, len(N)), np.nan), c[:-1, 74]]); gap = np.log(o[:, 0] / pc); gap[np.abs(gap) > .25] = np.nan
    lr = np.log(c[:, 1:] / c[:, :-1]); lr = np.concatenate([np.log(c[:, :1] / o[:, :1]), lr], 1); mean = lambda x: np.nanmean(x, axis=-1, keepdims=True); dayr = np.log(c[:, 74] / pc); dayr[np.abs(dayr) > .35] = np.nan; roll = lambda x, w, f='mean', s=1: getattr(pd.DataFrame(x).rolling(w, min_periods=w // 2), f)().shift(s).to_numpy()
    sd = roll(dayr, 40, 'std'); mday = mean(dayr); res = dayr - mday
    for t in T:
        nowc = c[:, t - 1]; r0 = np.log(nowc / o[:, 0]); cv = v[:, :t].sum(1); ov = v[:, :3].sum(1); fwd = o[:, 72] / o[:, t] - 1; fwd[np.abs(fwd) > .6] = np.nan; late = o[:, 72] / o[:, t + 1] - 1; near = np.abs(nowc / pc - 1) > .09; h = np.log(o[:, 72] / o[:, t]); path = np.abs(lr[:, :t]).sum(1); sg = np.sign(lr[:, :t] - np.nanmean(lr[:, :t], axis=2, keepdims=True)); vw = (c[:, :t] * v[:, :t]).sum(1) / np.where(cv > 0, cv, np.nan)
        F = dict(gap=(gap - mean(gap)) / sd, since_open=(r0 - mean(r0)) / sd, gap_kept=np.clip(r0 / np.where(np.abs(gap) > .005, gap, np.nan), -5, 5), last_hour=(lr[:, t - 12:t].sum(1) - mean(lr[:, t - 12:t].sum(1))) / sd, last_15=(lr[:, t - 3:t].sum(1) - mean(lr[:, t - 3:t].sum(1))) / sd, vol_surprise=np.log((cv + 1) / (roll(cv, 20) + 1)), open_vol=np.log((ov + 1) / (roll(ov, 20) + 1)), pressure=np.nansum(sg * v[:, :t], axis=1) / np.where(cv > 0, cv, np.nan), straight=np.abs(r0) / path, vwap_gap=np.log(nowc / vw) / sd, habit=roll(h - mean(h), 20) / sd, habit5=roll(h - mean(h), 5) / sd, y_res=np.vstack([np.full((1, len(N)), np.nan), res[:-1]]) / sd, res5=roll(res, 5, 'sum') / sd, res20=roll(res, 20, 'sum') / sd, idvol=sd)
        F['shock'] = (F['gap'] + F['since_open']) * np.clip(F['vol_surprise'], 0, 3)
        mk = dict(m_gap=mean(gap)[:, 0], m_open=mean(r0)[:, 0], m_hour=mean(lr[:, t - 12:t].sum(1))[:, 0], m_breadth=np.nanmean(r0 > 0, axis=1), m_spread=np.nanstd(r0, axis=1), m_y=np.r_[np.nan, mday[:-1, 0]], dow=days.dayofweek.to_numpy())
        d = pd.DataFrame({k: x.ravel() for k, x in F.items()} | {k: np.repeat(x, len(N)) for k, x in mk.items()}, dtype='float32').replace([np.inf, -np.inf], np.nan); d['day'] = np.repeat(days, len(N)); d['name'] = np.tile(N, len(days)); d['t'] = t; d['y'] = fwd.ravel().astype('float32'); d['ylate'] = late.ravel().astype('float32'); d = d.assign(near=near.ravel()); R.append(d[d.y.notna() & d.idvol.notna()])
    P = pd.concat(R, ignore_index=True); P['name'] = P.name.astype('category'); P.to_parquet(work / 'sameday.parquet'); print(P.shape)


def predict(P, years):
    X = [a for a in P if a not in ('day', 'name', 'y', 'ylate', 'near')]; q = pd.Series(np.nan, P.index); g = P.groupby(['day', 't']).y; t = (P.y - g.transform('mean')).clip(-.05, .05); imp = 0
    for y in years:
        a, b = P.day.dt.year < y, P.day.dt.year == y; m = lgb.train(dict(objective='l2', learning_rate=.04, num_leaves=31, min_data_in_leaf=2000, feature_fraction=.6, bagging_fraction=.6, bagging_freq=1, lambda_l2=20, num_threads=4, seed=1, verbose=-1), lgb.Dataset(P.loc[a, X], t[a]), 200); q[b] = m.predict(P.loc[b, X]); imp = imp + m.feature_importance('gain')
    return q, [X[i] for i in np.argsort(-imp)[:10]]


def book(P, q, t, n, cost=COST, col='y', side=0):
    d = P.loc[(P.t == t) & ~P.near, ['day', col]].set_axis(['day', 'y'], axis=1).assign(q=q).dropna(); g = d.groupby('day').q; lo, sh = g.rank(ascending=False, method='first') <= n, g.rank(method='first') <= n
    L, H = d[lo].groupby('day').y.mean(), d[sh].groupby('day').y.mean(); return (L - H) / 2 - cost if side == 0 else side * (L if side > 0 else H) - cost


def rep(b): w = b.sort_values(ascending=False); return dict(per_trade_before=round(float(b.mean() + COST) * 1e4, 1), after=round(float(b.mean()) * 1e4, 1), net_year=round(float(b.mean()) * 24800, 1), t=round(float(nw(b, 5)), 2), t_before=round(float(nw(b + COST, 5)), 2), without_best5=round(float(w.iloc[5:].mean()) * 24800, 1), by_year={int(y): round(float(v) * 100, 1) for y, v in b.groupby(b.index.year).sum().items()})


if __name__ == '__main__':
    st, old, new, work = sys.argv[1], *map(pathlib.Path, sys.argv[2:5])
    if st == 'build': build(old, new, work)
    else:
        P = pd.read_parquet(work / 'sameday.parquet'); P = P[P.day < '2024-01-01'].reset_index(drop=True); q, top = predict(P, range(2018, 2024)); out = {}; print('most useful:', top)
        for t in T:
            for n in (3, 5, 10): out[f'{t},{n}'] = rep(book(P, q, t, n)); print(f'{9 + (15 + t * 5) // 60}:{(15 + t * 5) % 60:02d}', n, out[f'{t},{n}'], flush=True)
        for t in (12, 24):
            for n in (3, 5, 10):
                hard = charges(1e5, .0005); print('CHECKS', t, n, {a: (lambda b: (round(b.mean() * 1e4, 1), round(nw(b, 5), 2)))(b) for a, b in {'0.05% slippage': book(P, q, t, n, hard), '5 min late': book(P, q, t, n, COST, 'ylate'), 'late + 0.05%': book(P, q, t, n, hard, 'ylate'), 'buys only': book(P, q, t, n, COST, 'ylate', 1), 'shorts only': book(P, q, t, n, COST, 'ylate', -1)}.items()}, flush=True)
        (work / 'sameday_dev.json').write_text(json.dumps(out))
