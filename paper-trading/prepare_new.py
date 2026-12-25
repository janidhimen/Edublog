"""python prepare_new.py NEW_FOLDER OUT part parts : 5-minute bars for the companies in groups.json"""
import sys, json, glob, pathlib, numpy as np, pandas as pd, pyarrow.parquet as pq
src, out, k, n = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); out.mkdir(exist_ok=True)
G = json.loads((src / 'groups.json').read_text()); want = {('M&M' if x == 'MM' else x): x for g in 'ABC' for x in G[g]}; idx = []
for f in sorted(glob.glob(str(src / 'm?.parquet'))):
    m = pq.ParquetFile(f).metadata
    for i in range(m.num_row_groups): s = m.row_group(i).column(0).statistics; idx.append((s.min, s.max, f, i))
for sym in sorted(want)[k::n]:
    d = pd.concat([(lambda t: t[t.symbol == sym])(pq.ParquetFile(f).read_row_group(i, columns=['symbol', 'timestamp', 'open', 'high', 'low', 'close', 'volume']).to_pandas()) for a, b, f, i in idx if a <= sym <= b])
    if d.empty: print('none', sym); continue
    t = d.timestamp.dt.tz_convert('Asia/Kolkata').dt.tz_localize(None) if d.timestamp.dt.tz is not None else d.timestamp + pd.Timedelta('5h30min')
    m = t.dt.hour * 60 + t.dt.minute - 555; d = d.assign(date=t, day=t.dt.normalize(), bar=(m // 5).astype('int16'))[(m >= 0) & (m < 375) & (d.close > 0)].sort_values('date').drop_duplicates('date')
    b = d.groupby(['day', 'bar']).agg(open=('open', 'first'), high=('high', 'max'), low=('low', 'min'), close=('close', 'last'), volume=('volume', 'sum'), first_close=('close', 'first'), n=('close', 'size')).reset_index(); b['volume'] = b.volume.astype('float64')
    b = b[b.groupby('day').bar.transform('size') >= 70]; b.to_parquet(out / f'{want[sym]}.parquet')
print('part', k, 'done')
