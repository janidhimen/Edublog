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
