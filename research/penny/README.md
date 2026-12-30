# Liquid $1 to $5 stocks (entry 173)

Rules: `PREREGISTRATION_173.md`. Code: `setups.py`. Full results: `setups_output.txt`. Data: DoltHub `post-no-preference/stocks`, not stored here; export `symbol.csv`, `split.csv` and the price pickles to a folder first.

**Result: 0 of 40 combinations pass.** Judged on 2019-2022 and 2023-2026.

- Buying any stock in the group at the next open loses about 1% a trade after costs, at holds of 1, 5 and 10 days. The assumed round-trip cost is 0.8% for a typical stock.
- High volatility hurts. Uptrends in the most volatile third lose more than uptrends in the calmest third at every hold.
- Five combinations average above zero in both halves without passing: breakout on 2x volume (10 and 20 days), squeeze breakout (10 and 20 days) and within 5% of the 1-year high (20 days). None has t of 2 against the group in either half, and all five lose money without their best 1% of trades. Breakout held 10 days: +0.11% and +0.85%, t 0.8 and 1.7; the typical trade loses 4.2%, 40% win, and it loses 1.4% a trade without the best 1% of trades.
- Popping 10% on 3x volume is the worst thing to buy: the typical trade loses 8% in 10 days. Shorting it is not a free answer: the worst 10-day short lost 400% and borrowing fees are not counted.
- The +17% average for squeeze breakouts held 20 days (2023-26) is mostly one stock, QMMM, which went from $11 to $207 in a day in September 2025.

`setups.screen()` lists a day's stocks with their setups. It is a filter for liquidity and chart shape, not a signal.

# Watchlists under 50 cents (`watchlist.py`)

Two lists for the investor's own judgement: quick movers (largest typical daily high-low range) and range traders (rules at the top of the file). At least $250,000 of trading on a typical day.

How ranges held, for stocks closing near the floor, next 10 sessions, after 2% costs (roughly IBKR's fee both ways, spread not included):

| | 2019-22 | 2023-26 |
|---|---|---|
| Reached the top quarter first | 17% | 19% |
| Closed 10% under the floor first | 32% | 42% |
| Average trade | -1.7% | -3.5% |
| Typical trade | -5.8% | -9.7% |

Stocks that stopped trading within the window are not counted, so the real figures are somewhat worse. Descriptive, not pre-registered.

# Real companies (`real.py`)

Stocks under 50 cents next to sales, cash and debt from SEC filings (matched by company name; needs the `frames` files from data.sec.gov). Bad figures do occur in the filings, so check the numbers of any name before using them.

How stocks at 10 to 60 cents did over the next 60 sessions, first session of each month, before costs. Descriptive, not pre-registered.

| | Doubled at some close | Ended down half or more | Typical result |
|---|---|---|---|
| Sales $100M+, 2019-22 | 27% | 17% | -12% |
| Other stocks (sales under $20M or none found), 2019-22 | 21% | 18% | -17% |
| Sales $100M+, 2023-26 | 15% | 31% | -30% |
| Other stocks (sales under $20M or none found), 2023-26 | 14% | 35% | -32% |

Real sales help a little, not much. The same stock appears in several months, so the counts overlap.

# Repeat bouncers (`bounces.py`)

Idea: GoPro and Destination XL keep bottoming and jumping. Do stocks with that habit keep doing it? Bought 40% under the last high, sold at +40%, at a close 20% under the purchase price, or after 60 sessions. Rules were set before the first run; before the bid/ask spread.

| | Trades | Hit +40% | Stopped | Average | Typical |
|---|---|---|---|---|---|
| 3 or more 40% rises in the past year, 2019-22 | 2,285 | 34% | 56% | +2.1% | -20.4% |
| 1 or 2 rises, 2019-22 | 1,812 | 31% | 55% | +1.1% | -20.4% |
| 3 or more 40% rises in the past year, 2023-26 | 5,109 | 31% | 61% | -1.0% | -20.7% |
| 1 or 2 rises, 2023-26 | 2,158 | 30% | 51% | +2.1% | -20.0% |

Past bounces do not predict the next one. The 3% spread takes away the 2019-22 gain.
