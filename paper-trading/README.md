# 5-minute paper trading study

Can RSI, MACD and other technical measures predict the next move of large NSE shares well enough to earn money? **Not after charges.** Education and research only, not advice.

| Final test, Jan 2024 to 8 Apr 2026 (paper account of Rs 10,00,000) | |
|---|---|
| Next-minute direction right | 52.4% |
| Trades | 332 |
| Average result per trade before / after charges | +0.012% / -0.110% |
| Profit after charges | Rs -36,638 (fixed rule: failed) |

See `PLAN.md` for the rules fixed in advance and the `results_*.json` files for every setting tried.

Run: `prepare.py` (minutes to 5-minute bars), `study.py build`, `study.py dev`, `final_test.py`. Tests: `pytest`. Prices are not stored here.

Limits: NSE only, no BSE; companies are ones that are large today; charges and 0.02% slippage a side are estimates; short sales are assumed always possible.

## 15-minute candles and chart patterns

Engulfing, hammer/shooting star, morning/evening star, inside bar, three soldiers/crows, 15-minute opening range breakout and the indicator rules: **every one lost after charges**, at every holding time, in both company groups (`patterns15.py`).

| Chosen model setting, Jan 2024 to 8 Apr 2026 | Group A (same 50 companies) | Group B (45 unused companies) |
|---|---|---|
| Trades | 246 | 243 |
| Profit after charges on Rs 10,00,000 | Rs -453 | Rs +45,363 |
| Without the best 5 days | Rs -64,377 | Rs -32,533 |
| t-value | -0.01 | 0.90 |

It failed the rule fixed in `PLAN.md`: both groups had to make a profit, also without the best 5 days.

## 30- and 60-minute candles

All 154 pattern and indicator results (11 rules, every holding time, both groups) lost after charges in 2024-2026.

| Chosen model setting, Jan 2024 to 8 Apr 2026 | 30 min: strongest 1%, held to 15:15 | 60 min: strongest 0.1%, held 1 candle |
|---|---|---|
| Group A: trades, profit, t | 773, Rs +63,359, 0.86 | 51, Rs +34,879, 0.78 |
| Group B: trades, profit, t | 905, Rs +8,232, 0.10 | 76, Rs +47,677, 0.92 |
| Without best 5 days, A / B | Rs -38,079 / -77,217 | Rs -12,535 / -20,232 |

Both failed the fixed rule: the profits depend on a few days and are too small to tell from luck.

## More data: 291 new companies and never-seen days (60-minute candles)

The fixed 60-minute setting, unchanged:

| | 291 new companies, Jan 2022 to 13 Nov 2026 | Never-seen days, 9 Apr to 13 Nov 2026, all 386 companies |
|---|---|---|
| Trades | 1,221 | 104 |
| Profit after charges on Rs 10,00,000 | Rs -1,27,895 | Rs -12,942 |
| t-value | -1.84 | -1.37 |

Failed. Learning again from more data also lost (Rs -8,211 and Rs -3,51,812 for the strongest 0.1% and 1%, 2024 to Nov 2026). All 33 rule and pattern results on the new companies lost after charges. The earlier small profits were not repeated.

The fixed **30-minute** setting (reported for information) did better on the new companies but not on the new days:

| 30-minute setting, held to 15:15 | Trades | Profit after charges | t |
|---|---|---|---|
| 291 new companies, 2022-2026 | 10,094 | Rs +5,41,025 (Rs +3,33,433 without its best 5 days) | 1.67 |
| Same, with 0.05% slippage a side instead of 0.02% | 10,094 | Rs -64,615 | -0.20 |
| Never-seen days, all companies | 1,328 | Rs -1,26,219 | -1.26 |

## Own indicators, events, market and flows (fifth study)

Final period Jan 2024 to 13 Nov 2026, opened once, settings fixed before. No model is right every time.

| | Same day: at 10:15 buy best 3, short worst 3, close 15:15 | Swing: best 10 of 300 shares, held 10 days |
|---|---|---|
| Profit a year after charges | 35.2% (t 4.04) | 16.2%, against 9.6% for all 300 shares (t of the difference 1.03) |
| Harder costs | 20.3% (0.05% slippage a side, t 2.33) | 13.7% |
| Without its best 5 days | 30.3% | still 4.3% a year ahead |
| Days or years | up on 57% of days; 2024 +73%, 2025 +7%, 2026 +21% | ahead in 2024 and 2026, behind in 2025 |
| Worst fall | 16% (27% with harder costs) | 22% |

Both passed the rule written before. Limits found afterwards:

- Estimated real slippage of the same-day picks is about 0.05% a side (from price bounce, `cost_check.py`). At that cost 2025-26 made -0.2% a year: nearly all profit came in 2024. Break-even is about 0.09%.
- The same-day profit comes from group C; the 95 larger companies alone lost 9.3% a year.
- Short selling gives most of it, and brokers do not allow intraday shorts in every such share. This was not checked.
- Timing the Nifty with trend, VIX, breadth or foreign flows did not beat holding it in 2013-2023.
- News was not tested directly: the free dated news covers only Sep 2024 to Jan 2025. Unusual price-and-volume jumps stand in for events.
