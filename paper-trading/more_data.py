"""python more_data.py build|run NEW_BARS WORK GROUPS_JSON [60|30]   Fourth study: more companies and never-seen days."""
import sys
argv = sys.argv[:]; Z = int(argv[5]) if len(argv) > 5 else 60; sys.argv = [argv[0], 'x', 'x', 'x', str(Z)]
from patterns15 import *
import signals
W = pathlib.Path(argv[3]); G = json.loads(pathlib.Path(argv[4]).read_text()); NEW = pd.Timestamp('2026-04-09'); X = FEATURES + PAT


def build(bars):
    for g in 'ABC':
        fs = [bars / f'{n}.parquet' for n in G[g] if (bars / f'{n}.parquet').exists()]
        with ProcessPoolExecutor(4) as ex: p = pd.concat(list(ex.map(one, fs)), ignore_index=True)
        p['name'] = p.name.astype('category'); p = add_market(p); p['grp'] = g; p.to_parquet(W / f'n{Z}{g}.parquet')
        y = p.y1.abs(); print(g, len(fs), 'companies', len(p), 'rows', p.day.min().date(), p.day.max().date(), 'moves over 10% in one candle:', int((y > 1000).sum()))


def get(g): return pd.read_parquet(W / f'n{Z}{g}.parquet').query('bar <= @LAST - 2')


def line(tag, p, q, cut, h, slip=.0002):
    days = pd.DatetimeIndex(sorted(p.day.unique())); y = p[f'y{h}'].to_numpy(); ok = np.isfinite(y) & (y != 0); t = run(p, q, cut, h); extra = (charges(1e5, slip) - charges()) * 1e4; t['rupees'] = (t.net - extra) * 10; t['net'] -= extra
    if len(t) < 10: print(tag, 'only', len(t), 'trades'); return
    s = account.summary(t, days); s['direction_right_%'] = round(float((np.sign(q[ok]) == np.sign(y[ok])).mean() * 100), 2); k = ok & (np.abs(q) > cut); s['all_signals'] = [int(k.sum()), round(float((np.sign(q[k]) * y[k]).mean()), 1)]
    OUT[tag] = s; print(tag, {a: s[a] for a in ('trades', 'days_traded', 'of_days', 'winners', 'per_trade_before', 'per_trade_after', 'profit', 'per_year_pct', 'worst_fall_pct', 't', 'profit_without_best_5_days', 'by_year', 'direction_right_%', 'all_signals')}, flush=True)


def go():
    global OUT; OUT = {}; b = json.loads((W / f'dev{Z}.json').read_text())['best']; h, cut = b['hold'], b['cut']; m = lgb.Booster(model_file=str(W / f'm{Z}_{h}.txt')); print('FIXED', b['kind'], h, round(cut, 2)); D = {g: get(g) for g in 'ABC'}
    for g in 'ABC': D[g]['q'] = m.predict(D[g][X], num_threads=4)
    c = D['C']; line('T1 C 2022-2026', c, c.q.to_numpy(), cut, h); line('T1 C 2022-2026, harder costs', c, c.q.to_numpy(), cut, h, .0005)
    new = pd.concat([d[d.day >= NEW] for d in D.values()], ignore_index=True)
    for g in 'ABC': d = new[new.grp == g]; line(f'T1 new days {g}', d, d.q.to_numpy(), cut, h)
    line('T1 new days A+B+C', new, new.q.to_numpy(), cut, h)
    if Z != 60: return
    OUT['rules C'] = {f'{n} | {k}': score(c.day, s, c[f'y{k}'].to_numpy()) for n, s in sides(c).items() for k in HOLD}; v = [(r['after'], r['before'], n) for n, r in OUT['rules C'].items() if r]; print('RULES on C', len(v), 'profitable after costs:', sum(a > 0 for a, *_ in v), 'best', max(v), 'worst', min(v))
    old = pd.concat([load(W, g, 2015, 2022) for g in 'AB']); tr = pd.concat([old, c[c.day.dt.year == 2022]], ignore_index=True); va = pd.concat([load(W, g, 2023, 2023) for g in 'AB'] + [c[c.day.dt.year == 2023]], ignore_index=True); k = tr.y1.notna()
    m2 = lgb.train(dict(objective='l2', learning_rate=.04, num_leaves=31, min_data_in_leaf=2000, feature_fraction=.7, bagging_fraction=.7, bagging_freq=1, lambda_l2=10, num_threads=4, seed=1, verbose=-1), lgb.Dataset(tr.loc[k, X], tr.loc[k, 'y1'].clip(-150, 150)), 200); print('T2 learned on', int(k.sum()), 'candles')
    qv = np.abs(m2.predict(va.loc[va.y1.notna(), X])); te = pd.concat([d[d.day >= '2024-01-01'] for d in D.values()], ignore_index=True); te['q'] = m2.predict(te[X], num_threads=4)
    for pct in (.1, 1):
        cu = float(np.quantile(qv, 1 - pct / 100)); line(f'T2 strongest {pct}%, 2024-Nov 2026', te, te.q.to_numpy(), cu, 1); n = te[te.day >= NEW]; line(f'T2 strongest {pct}%, new days', n, n.q.to_numpy(), cu, 1)


if argv[1] == 'build': build(pathlib.Path(argv[2]))
else:
    assert not (W / f'more{Z}.json').exists(), 'Already run.'; go(); (W / f'more{Z}.json').write_text(json.dumps(OUT, indent=1))
