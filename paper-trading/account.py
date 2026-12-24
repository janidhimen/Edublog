"""Paper account: Rs 10,00,000, Rs 1,00,000 a trade, at most 10 open trades, one per share, all closed the same day."""
import numpy as np, pandas as pd
from signals import charges


def run(p, pred, cut, hold, capital=1e6, size=1e5, slots=10, slip=0.0002):
    y = p[f'y{hold}'].to_numpy(); k = np.isfinite(y) & (np.abs(pred) > cut)
    s = pd.DataFrame(dict(day=p.day.to_numpy()[k], bar=p.bar.to_numpy()[k].astype(int), name=p.name.astype(str).to_numpy()[k], pred=pred[k], y=y[k]))
    s['strength'] = -s.pred.abs(); s = s.sort_values(['day', 'bar', 'strength']); cost = charges(size, slip) * 1e4; out = []; today = None
    for r in s.itertuples():
        if r.day != today: today, busy = r.day, {}
        busy = {n: e for n, e in busy.items() if e > r.bar + 1}  # a slot frees when its exit bar opens
        if r.name in busy or len(busy) >= slots: continue
        busy[r.name] = r.bar + 1 + hold; side = 1 if r.pred > 0 else -1; out.append((r.day, r.bar, r.name, side, side * r.y, side * r.y - cost))
    t = pd.DataFrame(out, columns=['day', 'bar', 'name', 'side', 'gross', 'net']); t['rupees'] = t.net / 1e4 * size
    return t


def summary(t, days, capital=1e6):
    d = t.groupby('day').rupees.sum().reindex(days, fill_value=0.); eq = capital + d.cumsum(); best = d.sort_values(ascending=False); yr = len(days) / 248
    return dict(trades=len(t), days_traded=int((d != 0).sum()), of_days=len(days), winners=round(float((t.net > 0).mean() * 100), 1), per_trade_before=round(float(t.gross.mean()), 1), per_trade_after=round(float(t.net.mean()), 1),
                profit=round(float(d.sum())), per_year_pct=round(float(d.sum() / capital / yr * 100), 2), worst_fall_pct=round(float(((eq / np.maximum(eq.cummax(), capital)) - 1).min() * 100), 1), t=round(float(d.mean() / d.std() * len(d) ** .5), 2),
                profit_without_best_5_days=round(float(best.iloc[5:].sum())), by_year={int(k): round(float(v)) for k, v in d.groupby(d.index.year).sum().items()})
