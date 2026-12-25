"""python final5.py WORK : opens Jan 2024 - Nov 2026 once, for the two fixed settings."""
import sys, json, pathlib, numpy as np, pandas as pd
import swing, sameday as sd
from signals import charges
W = pathlib.Path(sys.argv[1]); f = W / 'final5.json'; assert not f.exists(), 'Already opened.'; O = {}
G = json.loads((W.parent / 'up/groups.json').read_text()); P = pd.read_parquet(W / 'sameday.parquet'); q, top = sd.predict(P, [2024, 2025, 2026]); m = P.day >= '2024-01-01'; P, q = P[m], q[m]
for a, k in {'fixed setting': {}, '0.05% slippage': dict(cost=charges(1e5, .0005)), '5 min late': dict(col='ylate'), 'buys only': dict(side=1), 'shorts only': dict(side=-1)}.items(): b = sd.book(P, q, 12, 3, **k); O['T1 ' + a] = sd.rep(b) | dict(days=len(b), days_up=round(float((b > 0).mean() * 100), 1), after=round(float(b.mean()) * 1e4, 1), worst_fall=round(float((b.cumsum() - b.cumsum().cummax()).min() * 100), 1)); O['T1 ' + a].pop('per_trade_before') if a in ('0.05% slippage',) else 0
for a, g in {'A+B': G['A'] + G['B'], 'C': G['C']}.items(): z = P.name.isin(g); O['T1 only ' + a] = sd.rep(sd.book(P[z], q[z], 12, 3))
b = sd.book(P, q, 12, 3); n = b[b.index >= '2026-04-09']; O['T1 9 Apr 2026 on'] = sd.rep(n); c = P[(P.t == 12) & ~P.near].assign(q=q); c = c.assign(r=c.groupby('day').q.rank(ascending=False, method='first'), s=c.groupby('day').q.rank(method='first')); O['T1 most used'] = dict(buy=c[c.r <= 3].name.value_counts().head(8).to_dict(), short=c[c.s <= 3].name.value_counts().head(8).to_dict())
del P; S = pd.read_parquet(W / 'swing.parquet'); q, top = swing.predict(S, 10, [2024, 2025, 2026]); m = S.day >= '2024-01-01'; S, q = S[m], q[m]
for a, c in {'fixed setting': .004, 'harder 0.50%': .005}.items(): b = swing.book(S, q, 10, 10, c); O['T2 ' + a] = swing.report(b, 10) | dict(days=len(b))
b = swing.book(S, q, 10, 10); x = pd.read_parquet(W / 'market.parquet').nifty.pct_change().shift(-2).reindex(b.index); O['T2 nifty_year'] = round(float(x.mean() * 24800), 1); O['T2 by year net'] = {int(y): round(float(v * 100), 1) for y, v in b.net.groupby(b.index.year).sum().items()}; d = S[['day', 'name', 'beta', 'idvol']].assign(q=q); d = d[d.q.groupby(d.day).rank(ascending=False) <= 10]; O['T2 picks rank'] = dict(beta=round(float(d.beta.mean()), 2), risk=round(float(d.idvol.mean()), 2))
f.write_text(json.dumps(O, indent=1, default=float))
for a, v in O.items(): print(a, json.dumps(v, default=float))
