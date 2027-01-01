# Moving-average sell triggers on 3x funds, with the swing trade for the down phase: pre-registration (entry 129)

Written 2026-12-23 before any result below was computed. Nothing below may change after results are seen.

User direction: an earlier project of theirs sold to cash when one moving average crossed below another. With the swing
method added there should be ways to avoid the downside, or make money from it.

## Already seen

A monthly 10-month average on 3x funds (entries 95, 98-100, 117, 119): about +12.9% a year and a -62% fall for 3x S&P 500,
helpful in 2000-12 and not in 2013-26. Entry 128: the dip signal earned nothing before about 1990. Daily crosses, and
crosses combined with the swing trade, have not been tested.

## Rules

- Markets: 3x S&P 500, 3x Nasdaq-100, 3x chips (synthetic, same cost model as entry 127; SMH from 2000, the chip index before).
- Uptrend: the index's fast average is at or above its slow average at the close. Pairs, in days: 1/200, 10/50, 20/50,
  20/200, 50/200. Checked daily, traded at that close, 9 bp for each switch.
- In the uptrend hold the 3x fund with the whole account. In the downtrend do one of:
  - CASH Treasury bills.
  - SWING the swing plan (3x S&P 500 and Nasdaq-100, or SOXL for chips), with its regime gate where the data exist.
  - BONDS 10-year Treasuries, unlevered, from the daily 10-year yield (from 1962).
  - SHORT chips only: 1x short the chip fund. The broad US market is never shorted, a standing rule.
- Idle cash earns bills in every version, the baselines included.

3 markets x 3 actions + 1 = 10 trials, each run on all five pairs.

## Periods

A July 2000-2006, B 2007-2016, C 2017 to 30 November 2026. Holdouts: S&P 500 H1 October 1928-1949 and H2 1950-1986;
Nasdaq-100 October 1986 to June 2000; chips June 1995 to June 2000. BONDS uses H2 only from 1962 and skips H1.

## Verdicts, per market and action

- AVOIDS THE DOWNSIDE: against buying and holding the 3x fund, higher CAGR over 2000-2026 and in each holdout, and a
  smaller maximum drawdown in A, B, C and each holdout, for at least 4 of the 5 pairs.
- BEATS THE SWING PLAN: CAGR above the swing plan in the same fund in each of A, B and C, with no maximum drawdown deeper
  than -60%, for at least 4 of the 5 pairs.
- SWING HELPS: SWING has a higher CAGR than CASH in A, B and C for at least 4 of the 5 pairs.

Descriptive: 2x versions; real SOXL, TQQQ and UPRO from June 2011 with $1,000 plus $150 a month; trades a year; each
trigger's state today.
