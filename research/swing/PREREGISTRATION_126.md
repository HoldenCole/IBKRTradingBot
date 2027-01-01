# One-day options on the big mean-reversion setups: pre-registration (entry 126)

Written 2026-12-23 before any trade result below was computed. Nothing below may change after results are seen.

User direction: zero-day or one-day options, used only on the big mean-reversion setups from earlier strategies (not a
flat selling program), by stock or something specific.

## Data

Real end-of-day bid and ask for every SPY option 2008-2025 and QQQ option 2011-2025 (lambdaclass/options_portfolio_backtester,
release data-v1, checksums verified). Seen so far: file layout and expiry coverage only. There are no intraday quotes, so
same-day (0DTE) trades cannot be tested. No usable free history of single-stock short-dated quotes was found.

## Setups, on SPY's and QQQ's own daily close

- S1 the live swing dip: 2-day RSI below 10 and (below the lower Bollinger band or above the 200-day average), Growth or
  Reflation, not fragile (entry 79).
- S2 deep band break: close 1% or more below the lower Bollinger(20,2) band (entry 83).
- S3 three-day drop of 5% or more (entry 83).
- S4 five-day drop beyond two sigma, sigma from the 60 days ending 5 days earlier (entry 83).

## Structures, bought at the setup day's close

- O1 call at the strike nearest the price.
- O2 call nearest 1% above.
- O3 call spread: buy nearest the price, sell nearest 2% above.
- O4 put credit spread: sell nearest the price, buy nearest 2% below.

Buy at the ask, sell at the bid, $0.65 a contract a leg. At expiry each in-the-money leg is closed at intrinsic value less
$0.02 a share and $0.65; worthless legs cost nothing. Return is on money at risk: premium paid plus fees, or width less
credit plus fees. Rows with a zero or crossed quote are skipped.

## Horizons

- H1 one day: only setup days with an expiry at the next session; held to that close. This is the primary question.
- H2 a few days: the nearest expiry 2 to 5 sessions out, sold when the index closes above its 5-day average or at expiry.

4 setups x 4 structures x 2 horizons = 32 trials, SPY and QQQ pooled. t-statistics use one average per date.

## Verdicts

- PASS: mean return above 0 in 2008-2016 and 2017-2025, and significant after the Holm correction across the 32 (5%).
- LEAD: mean above 0 in both halves and t of 2 or more, but not Holm.
- Otherwise no. Fewer than 30 dates is "too few".

For each trial also shown: the same structure on every other day with the same expiry type (is it the setup or just the
option), and 3x the ETF held over the same days. For a pass or lead: $1,000 plus $150 a month in whole contracts with 25%
of the account at risk a trade, against the 3x fund on the same trades.

## Part B: single stocks, without option prices

AAPL, MSFT, NVDA, AMZN, META, GOOGL, TSLA, AMD (chosen today for their liquid short-dated options, so with hindsight),
2012 to 30 November 2026, S1, S2 and S4 on the stock's own chart. The most a next-day at-the-money call could cost and
break even is its average payoff, written as a multiple of 0.4 x the stock's 20-day daily volatility. The same multiple is
measured for what SPY and QQQ calls really cost at their H1 setups. A stock setup is "worth buying data for" if its
break-even multiple is at least 1.2 times what the market charged on SPY and QQQ in the same setup, in both 2012-2019
and 2020-2026.
