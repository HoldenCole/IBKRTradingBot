# The deep band break in SOXL and the 3x funds, at bigger size: pre-registration (entry 127)

Written 2026-12-23 before any result below was computed. Nothing below may change after results are seen.

User direction: test the deep band break (close 1% or more below the lower Bollinger(20,2) band on SPY or QQQ) in SOXL
and the 3x funds, with bigger positions.

## Already seen

Entry 83 (SPY 1993 on, QQQ 1999 on) and entry 126 (3x fund, 2008-2025) showed the bounce after this setup is positive.
So the setup itself is not on trial from 1993. What is new: its use outside the regime gate, bigger size, SOXL, and
every period before 1993. The live rule already buys most deep breaks at half size when the gate is open.

## Baselines

- V3: SPY and QQQ dip signals held in SOXL (the paper strategy). V0: the same held in 3x SPY and 3x QQQ (the live plan).
- Two half slots; exit above the 5-day average or after 10 days; 9 bp a side; idle cash earns nothing; synthetic 3x.

## Candidates, each applied to V3 (-S) and to V0 (-L)

- G ignore the gate: a deep break is bought even when the regime gate is shut. Half slot as usual.
- B bigger: a deep break takes all the free cash instead of a half slot. Gate still applies.
- GB both.

A deep break needs no RSI condition. If both indexes signal on one day, the lower RSI goes first. Six candidates.

## Periods

A July 2000-2006, B 2007-2016, C 2017 to 30 November 2026.
Holdout for -S: H, June 1995 to June 2000, index signals, 3x the chip index.
Holdout for -L: X, January 1987 to May 1995, S&P 500 and Nasdaq-100 index signals and 3x the same indexes. It contains
the October 1987 crash. No chip index exists for 1987, so for SOXL that risk can only be inferred from -L.

## Verdicts, against the matching baseline

- UPGRADE: higher CAGR and no worse maximum drawdown in A, B, C and the holdout.
- HIGHER-RETURN OPTION: higher CAGR in all four and maximum drawdown no deeper than -60% in any.
- Otherwise no.

For anything that earns a verdict:

1. Random control (B and GB): 200 runs giving the bigger size to the same number of randomly chosen signals. CAGR over A
   to C must beat the 95th percentile.
2. Neighbours: depth 0, 0.5, 1, 1.5, 2% and longest hold 5, 10, 15. CAGR above the baseline at the same longest hold in at
   least 10 of 15.

Failing either makes it a lead only.

Descriptive for all: the deep-break trades on their own by period (count, mean, win rate, worst), split by gate open or
shut; and real SOXL, UPRO and TQQQ from June 2011 with $1,000 plus $150 a month.
