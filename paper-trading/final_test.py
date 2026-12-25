"""python final_test.py WORK_FOLDER   One-time test on 2024-2026."""
import sys, json, pathlib
from study import *
import account
w = pathlib.Path(sys.argv[1]); assert not (w / 'final.json').exists(), 'The final test has already been run.'
te = load(w, 2024, 2026); dv = json.load(open(w / 'dev.json')); days = pd.DatetimeIndex(sorted(te.day.unique())); out = {'days': [str(days[0].date()), str(days[-1].date())]}
for h in (12, 3, 6):
    q = lgb.Booster(model_file=str(w / f'y{h}.txt')).predict(te[FEATURES], num_threads=4); r = te[f'y{h}'].to_numpy(); ok = np.isfinite(r) & (r != 0); cut = dv['model'][f'y{h}']['strongest 0.1%']['cut']
    t = account.run(te, q, cut, h); out[f'{h * 5} min' + (' MAIN' if h == 12 else '')] = account.summary(t, days) | {'direction_right_%': round(float((np.sign(q[ok]) == np.sign(r[ok])).mean() * 100), 2)}
    if h == 12: t.to_csv(w / 'final_trades.csv', index=False)
q = lgb.Booster(model_file=str(w / 'y1m.txt')).predict(te[FEATURES], num_threads=4); r = te.y1m.to_numpy(); ok = np.isfinite(r) & (r != 0)
out['next minute: direction right %'] = round(float((np.sign(q[ok]) == np.sign(r[ok])).mean() * 100), 2)
c = dv['model']['y1m']['strongest 1%']['cut']; out['next minute: strongest signals'] = score(te.day, np.where(q > c, 1, np.where(q < -c, -1, 0)), te.y1m.to_numpy())
out['textbook rules, 30 min'] = {n: score(te.day, s, te.y6.to_numpy()) for n, s in rules(te).items()}
(w / 'final.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
