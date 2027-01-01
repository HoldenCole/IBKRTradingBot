# Entry 173: which chart setups have paid on liquid $1 to $5 stocks? (committed before any result)

User request, 30 December 2026: a penny stock screener where volatility works in our favour, the technicals look good, and liquidity and spreads are acceptable. Before choosing "good technicals", test them.

**Data.** DoltHub `post-no-preference/stocks`: daily open, high, low, close and volume, not adjusted, 2011 to 29 December 2026, about 22,000 tickers including delisted ones, with a split table. Yahoo is not used, because it drops dead companies.

**Universe, judged at each day's close with that day's real price.** Close $1 to $5; median dollar volume of the last 20 days at least $5 million; at least 60 days of history; common shares and ADRs only (no ETFs, warrants, units, rights, preferred shares, notes, test issues).

**Setups (all known at the close).**
1. Uptrend: close above the 20- and 50-day averages, 20-day above 50-day
2. Breakout: highest close of 20 days on at least 2x the 20-day average volume
3. Pullback: close above the 50-day average, 2-day RSI under 10
4. Washed out: close below the lower Bollinger band (20, 2)
5. Pop: up 10% or more on at least 3x volume
6. Drop: down 10% or more on at least 3x volume
7. Squeeze: 20-day band width in the lowest fifth of its last 120 days the day before, then a close above the upper band
8. Near the high: within 5% of the 252-day high close (at least 252 days of history)
9. Uptrend (1) and 20-day volatility in the top third of the universe that day
10. Uptrend (1) and 20-day volatility in the bottom third

**Trade.** Buy at the next day's open, sell at the close after 1, 5, 10 or 20 sessions. If the ticker stops trading, sell at its last close, with a further 30% loss if that close is under $1. Splits are applied. An overnight move of more than 3x or less than one third with no split recorded is treated as a data error: the trade is dropped and counted. Cost for the round trip: 2 cents a share plus 0.2%.

**Judgement.** 40 combinations. Each day's trades are averaged first, then days; t values use calendar months as clusters. Compared with buying every stock in the universe at the same open. Two halves: 2011-2018 and 2019-2026.
PASS = after costs the average is above zero AND above the universe in both halves, with t of the excess at least 2 in each half, and the average is still above zero without its best 1% of trades.
Also reported: median trade, share of winners, 5th percentile, and the same setups as shorts before borrowing fees (information only).

Setups that beat the universe but lose money after costs do not pass: they are filters at best.

## Amendment, 30 December 2026, before any result was computed

The ticker list starts in October 2018: companies that disappeared earlier (RadioShack, Kodak's first listing, Alpha Natural) are missing, so 2011-2018 holds survivors only. The two halves used for judgement are therefore **2019-2022 and 2023-2026**, both complete. 2011-2018 is shown for information and cannot pass or fail anything.
