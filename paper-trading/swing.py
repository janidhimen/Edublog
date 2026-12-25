"""python swing.py build|dev|test DAY_PARQUET FPI_CSV WORK   Track 2 (swing) and Track 3 (Nifty timing)."""
import sys, json, pathlib, numpy as np, pandas as pd, lightgbm as lgb
SECT = ['BANKNIFTY', 'NIFTY IT', 'NIFTY AUTO', 'NIFTY PHARMA', 'NIFTY FMCG', 'NIFTY METAL', 'NIFTY REALTY', 'NIFTY ENERGY', 'NIFTY INFRA', 'NIFTY MEDIA', 'NIFTY PSU BANK', 'NIFTY OIL AND GAS']
COST = .0040; K = [1, 3, 5, 10]


def lost(M, days, bhav):
    """Companies missing from the main set (failed or merged), without those that only changed name."""
    b = pd.read_parquet(bhav); b['day'] = pd.to_datetime(b.TradeDate, format='mixed').dt.normalize(); b = b[~b.Symbol.isin(M['close'].columns)].drop_duplicates(['Symbol', 'day']); b = b[~b.Symbol.str.contains('BEES|ETF|LIQUID|NIFTY|GOLD|SILVER')]; ok = (b.Close * b.Volume).groupby(b.Symbol).transform('median') > 2e7; b = b[ok]
    m = {k: b.pivot(index='day', columns='Symbol', values=k.title()).reindex(days).astype('float64') for k in M}; a = M['close'].loc['2017-07':].pct_change(fill_method=None); keep = []
    for x in m['close']:
        r = m['close'][x].loc['2017-07':].pct_change(fill_method=None).dropna()
        if len(r) < 60: continue
        z = r.index[:250]; same = ((a.loc[z].sub(r[z], axis=0)).abs() < .0015).mean().max()
        if same < .8: keep.append(x)
    for x in keep:  # splits and bonus issues: opens near a simple fraction of the last close, on ordinary volume
        ratio = m['open'][x] / m['close'][x].ffill().shift(); calm = m['volume'][x] < 12 * m['volume'][x].rolling(20, min_periods=5).median().shift()
        for t in ratio.index[(ratio < .7) & calm]:
            f = min((1/2, 1/3, 2/3, 1/4, 1/5, 1/10), key=lambda q: abs(ratio[t] / q - 1))
            if abs(ratio[t] / f - 1) < .04:
                for k in ('open', 'high', 'low', 'close'): m[k].loc[m[k].index < t, x] *= f
                m['volume'].loc[m['volume'].index < t, x] /= f
    print('added back', len(keep), keep); return {k: pd.concat([M[k], m[k][keep]], axis=1) for k in M}


def mats(day):
    d = pd.read_parquet(day); s = pd.read_csv(pathlib.Path(day).parent / 'symbols.csv').set_index('symbol'); d['day'] = (d.timestamp + pd.Timedelta('5h30min')).dt.tz_localize(None).dt.normalize(); d = d[d.day >= '2006-01-01'].drop_duplicates(['symbol', 'day'])
    idx = s.index[s.type == 'INDEX']; bad = s.index[s.name.fillna('').str.contains('ETF|BEES|MUTUAL|LIQUID|NIFTY|FUND|SENSEX|GOLD |SILVER ', case=False)]
    I = d[d.symbol.isin(idx)].pivot(index='day', columns='symbol', values='close').astype(float); e = d[~d.symbol.isin(idx) & ~d.symbol.isin(bad)]; days = I.index[I.NIFTY.notna()]; M = {c: e.pivot(index='day', columns='symbol', values=c).reindex(days).astype('float64') for c in ('open', 'high', 'low', 'close', 'volume')}
    return lost(M, days, pathlib.Path(day).parent.parent / 'ext/bhav.parquet'), I.reindex(days)


def build(day, fpi, work):
    M, I = mats(day); o, h, l, c, v = (M[k] for k in ('open', 'high', 'low', 'close', 'volume')); n = np.log(I.NIFTY); mk = n.diff(); val = c * v
    liq = val.rolling(60, min_periods=40).median().shift(1); U = (liq.rank(axis=1, ascending=False) <= 300) & (c > 20) & c.notna() & o.notna(); lc = np.log(c); r = lc.diff(); r = r.where(r.abs() < .35)
    var = mk.rolling(120).var(); beta = (r.mul(mk, axis=0).rolling(120, min_periods=80).mean() - r.rolling(120, min_periods=80).mean().mul(mk.rolling(120).mean(), axis=0)).div(var, axis=0).clip(0, 3); e = r - beta.shift(1).mul(mk, axis=0); sd = e.rolling(60, min_periods=40).std().shift(1)
    vr = np.log((v + 1) / (v.rolling(20, min_periods=10).mean().shift(1) + 1)).clip(-3, 3); z = (e / sd).clip(-8, 8); shock = z * vr.clip(lower=0); big = (z.abs() > 2.5) & (vr > .7); on = np.log(o / c.shift()).where(lambda x: x.abs() < .35); intr = np.log(c / o); F = {}
    F['shock'] = shock; F['last_event'] = z.where(big).ffill(limit=40); pos = pd.DataFrame(np.arange(len(c))[:, None] * np.ones((1, c.shape[1])), c.index, c.columns); F['event_age'] = pos - pos.where(big).ffill(limit=40); F['since_event'] = e.cumsum() - e.cumsum().where(big).ffill(limit=40)
    F['gap_kept'] = ((c - c.shift()) / (o - c.shift()).where((on.abs() > .01))).clip(-3, 3); F['night_day_20'] = (on - intr).rolling(20).sum(); F['night_20'] = on.rolling(20).sum(); F['accum_20'] = (np.sign(e) * vr).rolling(20).sum(); F['accum_5'] = (np.sign(e) * vr).rolling(5).sum()
    for a in (1, 3, 5, 20): F[f'res_{a}'] = e.rolling(a).sum() / (sd * a ** .5)
    F['res_mom'] = (e.rolling(230, min_periods=150).sum().shift(20)) / (sd * 15); F['mom_120'] = lc.shift(5) - lc.shift(125); F['high52'] = c / h.rolling(250, min_periods=150).max(); F['squeeze'] = r.rolling(10).std() / r.rolling(60).std(); F['close_loc'] = ((c - l) / (h - l).replace(0, np.nan)).rolling(3).mean()
    F['idvol'] = sd; F['max_20'] = r.rolling(20).max(); F['beta'] = beta; F['season'] = sum(r.shift(250 * y - 10).rolling(10).sum() for y in (1, 2, 3)) / 3; F['size'] = liq
    sec = np.log(I[SECT]).diff(); yr = c.index.year; S5 = pd.DataFrame(np.nan, c.index, c.columns); S20 = S5.copy()
    for y in range(2008, yr.max() + 1):
        a = (yr == y - 1); X = sec[a].sub(mk[a], axis=0).fillna(0); E = e[a].fillna(0); C = (X - X.mean()).div(X.std() + 1e-9).T @ (E - E.mean()).div(E.std() + 1e-9) / a.sum(); best = C.fillna(-1).idxmax(); q = sec.sub(mk, axis=0); m = yr == y
        for w, T in ((5, S5), (20, S20)): R = q.rolling(w).sum(); T.loc[m] = R.loc[m, best.values].to_numpy()
    F['sector_5'], F['sector_20'] = S5, S20; rk = {k: x.where(U).rank(axis=1, pct=True).astype('float32') for k, x in F.items()}; raw = {k + '_raw': F[k].where(U).astype('float32') for k in ('shock', 'last_event', 'event_age', 'gap_kept', 'squeeze')}
    f = pd.read_csv(fpi); f['a'] = pd.to_datetime(f.nsdl_reporting_date); flow = f.groupby('a').equity_net_inr_crore.sum().reindex(c.index).fillna(0); vix = np.log(I['INDIA VIX']); G = pd.DataFrame({'mk1': mk, 'mk5': n.diff(5), 'mk20': n.diff(20), 'mk120': n.diff(120), 'trend': n - n.rolling(200).mean(), 'mkvol': mk.rolling(20).std(), 'vix': vix, 'vix5': vix.diff(5), 'vix_gap': vix - vix.rolling(60).mean(), 'breadth': (c > c.rolling(50).mean()).where(U).mean(axis=1), 'breadth5': (r > 0).where(U).mean(axis=1).rolling(5).mean(), 'flow5': flow.rolling(5).sum() / flow.rolling(250).std(), 'flow20': flow.rolling(20).sum() / flow.rolling(250).std(), 'dow': c.index.dayofweek, 'dom': c.index.day}, index=c.index).astype('float32')
    en = o.shift(-1).where(o.shift(-1) / c < 1.045); ex = o.fillna(c.ffill(limit=60)); Y = {k: (ex.shift(-1 - k) / en - 1).where(lambda x: x.abs() < .8) for k in K}
    P = pd.concat({k: x.stack(future_stack=True) for k, x in (rk | raw | {f'y{k}': y.where(U).astype('float32') for k, y in Y.items()}).items()}, axis=1); P = P[U.stack(future_stack=True).reindex(P.index).to_numpy()]; P.index.names = ['day', 'name']; P = P.reset_index().merge(G, left_on='day', right_index=True); P = P[P.day >= '2008-06-01']
    P['name'] = P.name.astype('category'); P.to_parquet(work / 'swing.parquet'); G['nifty_open'] = np.nan; G.assign(nifty=I.NIFTY, n500=I['NIFTY 500']).to_parquet(work / 'market.parquet'); print(P.shape, P.day.min(), P.day.max(), P.groupby('day').size().median())


def predict(P, k, years):
    X = [a for a in P if a not in ('day', 'name') and not (a[0] == 'y' and a[1:].isdigit())]; q = pd.Series(np.nan, P.index); t = P[f'y{k}'] - P.groupby('day')[f'y{k}'].transform('mean'); t = t.clip(-.15, .15); imp = 0; dn = np.array(sorted(P.day.unique()))
    for y in years:
        end = dn[np.searchsorted(dn, np.datetime64(f'{y}-01-01')) - k - 2]; a = (P.day < end) & t.notna(); b = P.day.dt.year == y
        m = lgb.train(dict(objective='l2', learning_rate=.03, num_leaves=31, min_data_in_leaf=1500, feature_fraction=.5, bagging_fraction=.6, bagging_freq=1, lambda_l2=20, num_threads=4, seed=1, verbose=-1), lgb.Dataset(P.loc[a, X], t[a]), 200); q[b] = m.predict(P.loc[b, X]); imp = imp + m.feature_importance('gain')
    return q, [X[i] for i in np.argsort(-imp)[:10]]


def book(P, q, k, n, cost=COST):
    """Money split in k parts; each day one part is renewed with the best n shares. Returns daily net, gross and comparison returns (per trade day, k-day return / k)."""
    d = P[['day', 'name', f'y{k}']].assign(q=q).dropna(); d = d.assign(rk=d.groupby('day').q.rank(ascending=False, method='first')); g = d[d.rk <= n].groupby('day')[f'y{k}'].mean() / k; b = d.groupby('day')[f'y{k}'].mean() / k; return pd.DataFrame({'net': g - cost / k, 'gross': g, 'all': b})


def nw(x, lag):
    x = np.asarray(x, float); x = x[np.isfinite(x)]; m = x.mean(); u = x - m; s = (u @ u) / len(x)
    for j in range(1, lag + 1): s += 2 * (1 - j / (lag + 1)) * (u[j:] @ u[:-j]) / len(x)
    return m / (s / len(x)) ** .5


def report(b, k):
    ex = b.net - b['all']; w = ex.sort_values(ascending=False); a = 248
    return dict(net_year=round(b.net.mean() * a * 100, 1), gross_year=round(b.gross.mean() * a * 100, 1), all300_year=round(b['all'].mean() * a * 100, 1), beats_by=round(ex.mean() * a * 100, 1), t_beats=round(nw(ex, k + 2), 2), t_net=round(nw(b.net, k + 2), 2), beats_without_best5=round(w.iloc[5:].mean() * a * 100, 1), worst_fall=round(float(((1 + b.net).cumprod() / (1 + b.net).cumprod().cummax() - 1).min() * 100), 1), beats_by_year={int(y): round(float(v * 100), 1) for y, v in ex.groupby(ex.index.year).sum().items()})


def timing(g, years, final=False):
    """Nifty or cash. Rules fixed by idea; results are next-day close to close, decided one day earlier."""
    r = g.nifty.pct_change().shift(-2)  # decide on day t, act at the close of t+1
    R = {'trend up': g.trend > 0, 'VIX calm': g.vix_gap < 0, 'breadth over half': g.breadth > .5, 'foreigners buying': g.flow20 > 0, 'panic buy (VIX jump, 5-day fall)': (g.vix5 > .15) & (g.mk5 < -.03)}
    vote = sum(R[a].astype(int) for a in ('trend up', 'VIX calm', 'breadth over half', 'foreigners buying')); R['2 of 4 votes'] = vote >= 2; R['3 of 4 votes'] = vote >= 3; R['trend up or panic buy'] = R['trend up'] | R['panic buy (VIX jump, 5-day fall)']; out = {}; m = g.index.year.isin(years)
    for a, s in R.items():
        s = s.astype(float); net = (s * r + (1 - s) * .05 / 248 - s.diff().abs().fillna(0) * .0005)[m].dropna(); h = r[m].reindex(net.index); ex = net - h; eq = (1 + net).cumprod(); out[a] = dict(net_year=round(net.mean() * 24800, 1), nifty_year=round(h.mean() * 24800, 1), beats_by=round(ex.mean() * 24800, 1), t_beats=round(nw(ex, 10), 2), sharpe=round(net.mean() / net.std() * 248 ** .5, 2), nifty_sharpe=round(h.mean() / h.std() * 248 ** .5, 2), worst_fall=round(float((eq / eq.cummax() - 1).min() * 100), 1), nifty_worst_fall=round(float(((1 + h).cumprod() / (1 + h).cumprod().cummax() - 1).min() * 100), 1), invested=round(float(s[m].mean() * 100)))
    return out


if __name__ == '__main__':
    st, day, fpi, work = sys.argv[1:5]; work = pathlib.Path(work)
    if st == 'build': build(day, fpi, work)
    if st == 'dev':
        P = pd.read_parquet(work / 'swing.parquet'); P = P[P.day < '2024-01-01'].reset_index(drop=True); out = {}
        for k in ([int(sys.argv[5])] if len(sys.argv) > 5 else K):
            q, top = predict(P, k, range(2013, 2024)); q.to_frame('q').to_parquet(work / f'swing_q{k}.parquet'); full = P.day >= '2018-01-01'
            for n in (10, 20, 50): out[f'{k} days, best {n}'] = report(book(P, q, k, n), k); out[f'{k} days, best {n}']['t_beats_2018_2023'] = report(book(P[full], q[full], k, n), k)['t_beats']; print(k, n, out[f'{k} days, best {n}'], flush=True)
            print('  most useful:', top, flush=True)
        (work / f"swing_dev{sys.argv[5] if len(sys.argv) > 5 else ''}.json").write_text(json.dumps(out))
    if st == 'timing':
        for a, x in timing(pd.read_parquet(work / 'market.parquet'), range(2013, 2024)).items(): print(a, x)
