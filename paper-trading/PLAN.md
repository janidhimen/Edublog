# Test plan (written before any result was seen)

**Question.** Can RSI, MACD and other technical measures on 5-minute bars predict the next move of large NSE shares well enough to earn money after real charges?

- **Data:** 1-minute NSE prices, Feb 2015 to Apr 2026 (public set `BharathPESU/nifty50-1min-data`), grouped into 5-minute bars.
- **Shares:** the 50 with the highest traded value in 2015, from those with data since 2015. The list itself holds companies that are large today, so results lean slightly optimistic.
- **Periods:** learn on 2015-2020, choose settings on 2021-2023, then run the final test on 2024-2026 **once**.
- **Targets:** (a) the next 1 minute, (b) moves over the next 5, 15, 30 and 60 minutes.
- **Honest timing:** a signal uses only finished bars. The trade is filled at the *next* minute's opening price. All trades close the same day, by 15:15.
- **Charges per round trip on a Rs 1,00,000 trade:** brokerage Rs 20 + 20, STT 0.025% on the sale, exchange 0.00307% each side, SEBI Rs 10 a crore, stamp duty 0.003% on the purchase, GST 18%. About 0.083%. Slippage is assumed at 0.02% each side. Total about 0.12%.
- **Compared with:** "price stays the same" and coin-flip trades.
- **Rule for going to paper trading as a money-making model:** profit after all charges on 2021-2023 *and* on the final test. If it fails, the paper account still runs as a learning tool, and is labelled as such.

## Fixed before the final test (24 Dec 2026)

- **Setting:** 60-minute holding time, model learned on 2015-2020, trade only when the predicted move is above 0.2428% (the strongest 0.1% of signals in 2021-2023). Chosen from six settings because it had the highest t-value (1.59).
- **Account:** Rs 10,00,000, Rs 1,00,000 a trade, at most 10 open trades, one per share.
- **Pass:** profit after charges on 2024-2026, and still a profit without its best 5 days. The other settings and the textbook rules are reported for information only and cannot replace it.
