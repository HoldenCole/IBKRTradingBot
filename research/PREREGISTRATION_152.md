# Splitting tech from the rest of the market: pre-registration (entry 152)

Written 2026-12-23 before any result below was computed. Nothing below may change after results are seen.

User direction: break tech out of growth and the S&P 500, and tell AI breaking apart from growth holding.

## Idea

The growth switch reads the S&P 500, which is now heavily tech. One number cannot tell "tech is breaking" from "the economy is breaking". Use two readings instead: tech (Nasdaq-100 against its own 10-month average) and everything else (the US market without tech against its own 10-month average).

## Data

Ex-tech market: Ken French 12 industries, value weighted by number of firms times average size, business equipment (computers, software, chips, electronics) removed; daily, dividends included, 1926 to 30 October 2026; after that RSP. It includes Amazon, Tesla and telecoms. The Nasdaq-100 before 2007 is price only, which favours the swap by about half a point a year; results that depend on that will be said to. 2x and 3x versions use the engine's own financing and fees. No 2x or 3x ex-tech fund exists, so anything that passes is repeated since 2007 with the Dow (DDM at 2x, UDOW at 3x).

## Already seen

Entry 150 (RSP trails QQQ in Growth months), entry 151 (tech leads Growth months in both eras, banks led 1987-1996), the August test of picking the best 12-month performer in Growth (failed). Expectation: no on return; possibly smaller falls.

## Trials (matrix v19 with its guard; MOD, AGG, VAGG; month-end readings, traded from the next session; 5 bp a side)

"Broken" = the Nasdaq-100's month close is below its 10-month average. Only Growth and Reflation months change, and only the Nasdaq slice.

- T1: tech broken, move the Nasdaq slice to ex-tech at the same leverage.
- T2: tech weaker than the rest (the ratio Nasdaq-100 / ex-tech below its 10-month average), same move.
- T3: T1, and tech alone cannot switch growth off: growth is on if the S&P 500 or ex-tech is above its average.
- T4: T1 checked daily: Nasdaq-100 below its 200-day average while ex-tech is above its own.
- T5: the opposite view: tech broken, move the Nasdaq slice to the tier's Stagflation book.

## Pass mark, AGG, both eras, at the close and one session late

Either (a) higher CAGR and maximum drawdown no more than 2 points deeper, or (b) maximum drawdown at least 3 points smaller and CAGR no more than 0.5 points lower. The same mark must hold in both eras. MOD and VAGG are reported. Five trials, so a lone narrow pass is a lead, not a result.

## Third period, never used in this project: 1927-1986

Month-end table from the French data, tech = business equipment: next month's return of tech and ex-tech when both are above their averages, only ex-tech is, only tech is, neither is. The same table for the two later eras. Then the stock-only version: hold tech while the whole market is above its 10-month average, bills otherwise; against T1, T3 and T5 done the same way. A pass above also needs the same sign here.
