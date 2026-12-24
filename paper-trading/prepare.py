"""Turn 1-minute CSV files into 5-minute bars:  python prepare.py RAW_FOLDER OUT_FOLDER part parts"""
import sys, pathlib, numpy as np, pandas as pd


def bars(path):
    d = pd.read_csv(path, dtype={c: 'float32' for c in ('open', 'high', 'low', 'close')} | {'volume': 'float64'})
    d['date'] = pd.to_datetime(d['date'].str.slice(0, 19)); d = d.drop_duplicates('date').sort_values('date')
    m = d.date.dt.hour * 60 + d.date.dt.minute - 555
    d = d[(m >= 0) & (m < 375) & (d.close > 0) & (d.open > 0)]; m = m[d.index]
    d['day'] = d.date.dt.normalize(); d['bar'] = (m // 5).astype('int16')
    b = d.groupby(['day', 'bar']).agg(open=('open', 'first'), high=('high', 'max'), low=('low', 'min'), close=('close', 'last'), volume=('volume', 'sum'), first_close=('close', 'first'), first_min=('date', 'first'), n=('close', 'size')).reset_index()
    full = b.groupby('day').bar.transform('size'); b = b[full >= 70]  # skips Muhurat and broken days
    return b.drop(columns='first_min')


if __name__ == '__main__':
    raw, out, k, n = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); out.mkdir(exist_ok=True)
    for f in sorted(raw.glob('*_minute.csv'))[k::n]:
        name = f.name[:-11]; b = bars(f); b.to_parquet(out / f'{name}.parquet'); print(name, len(b), b.day.min().date(), b.day.max().date(), round((b.close * b.volume)[b.day.dt.year == 2015].sum() / 1e7))
