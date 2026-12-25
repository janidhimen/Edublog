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

# Second study: 15-minute candles and patterns (written before its results)

- Same periods, charges, timing and account. Same 50 shares (group A) for learning and choosing.
- Adds candlestick patterns and the 15-minute opening range breakout (first close beyond the first candle's high or low, held to 15:15).
- Holding times: 15, 30, 60 minutes and until 15:15.
- Choose the one setting with the highest t-value of after-charge account profit on 2021-2023, group A.
- 2024-2026 was already opened once for the 5-minute study, so group A there is a second look. The cleaner check is **group B**: other companies in the data set with prices since 2017, never used so far. Days are the same, so it is fresher but not fully independent.
- **Pass:** profit after charges on 2024-2026 in both A and B, still a profit without the best 5 days, and t above 2 in at least one.

**Chosen before the final check:** model, strongest 0.1% of signals, held 60 minutes (2021-2023: Rs +80,022, t = 1.63, but only Rs 420 without its best 5 days).

# Third study: 30- and 60-minute candles (written before its results)

- Same as the 15-minute study: same patterns, charges, account, groups A and B, and periods. Trades are closed by 15:15 the same day.
- Holding times: 1 candle, 2 candles (30-minute candles also 4), and until 15:15. "Opening range" is the first 30 or 60 minutes.
- For each candle size, choose the one setting with the highest t-value on 2021-2023, group A, then check it on 2024-2026.
- **Pass:** as before, but t must be above 2.5 in at least one group, because 2024-2026 has now been looked at several times.

**Chosen before the final check:** 30-minute candles: model, strongest 1%, held to 15:15 (t = 1.20). 60-minute candles: model, strongest 0.1%, held 1 candle (t = 0.84).

# Fourth study: more data, 60-minute candles (written before its results)

- **New source:** `xxparthparekhxx/indian-stock-market-minute-data` (Upstox prices, 3 Jan 2022 to 13 Nov 2026).
- **Group C:** up to 300 companies never used so far, with the highest traded value in Jan-Mar 2022 (at least Rs 20 crore a day), so later success plays no part in the choice.
- **Never-seen days:** 9 Apr to 13 Nov 2026, for groups A, B and C.
- **Test 1, main:** the 60-minute model and setting already fixed in the third study, with nothing re-learned, on (a) group C, 2022-2026 and (b) A, B and C on the never-seen days. The fixed 30-minute setting is reported too.
- **Test 2, learning from more data:** the same 60-minute model learned again on A and B 2015-2022 plus C 2022; cut-offs for the strongest 0.1% and 1% from 2023; held 1 candle; tested on 2024 to Nov 2026 and on the never-seen days.
- Rules and patterns on 60-minute candles are repeated on group C.
- Costs as before (0.12%); a harder case uses 0.05% slippage each side, as group C shares are smaller.
- **Pass (60 minutes):** after charges, group C 2022-2026 shows a profit, still a profit without its best 5 days, and t above 2; and the never-seen days also show a profit.
