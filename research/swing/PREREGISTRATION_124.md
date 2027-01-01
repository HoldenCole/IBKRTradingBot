# Do not buy SOXL within five days of a fast chip rebound: pre-registration (entry 124)

Written 2026-12-22 before any result below was computed. Nothing below may change after results are seen.

User direction: price holds information, so a sell-off like 22 December can be anticipated from technicals. Tested as
a filter on the parallel SOXL swing strategy (entry 121, V3).

## What was already seen

A quick look on 22 December, with one definition, found the chip index lower five days after 14 of 22 fast rebounds in
1994-2006 and 5 of 6 since 2007. So the forward returns on that definition are known, and Part B is partly
in-sample. The filter's effect on the strategy, the neighbouring definitions and the random control were not seen.
The data stop on 30 November 2026, so the December 2026 rebound that prompted the idea is left out.

## The signal

Philadelphia Semiconductor index (^SOX, price only), at the close: up 12% or more over four sessions AND 20% or more
below its highest close of the past 252 sessions. The filter is ON if that was true at any of the last five closes,
today's included.

## Part A: the strategy (decides adoption)

Entry 121 V3 exactly (SPY and QQQ dip signals, same gate, exits and two slots, 3x SMH, 9 bp a side), from July 2000.
With the filter, no new trade opens at a close when it is ON. A signal that still holds once it is OFF may open then.
Open trades are left alone. Eras: 2000-2006 and 2007-2026.

Passes if CAGR is higher and maximum drawdown no worse in both eras, AND at least 10 trades are blocked in total.
Fewer than 10 blocked trades is reported as "too rare to judge", whatever the returns.

## Part B: the filter on its own (does the idea hold)

3x the chip index held every day (entry 95 cost model) against the same with cash for the five sessions after any close
that sets the signal; 9 bp a side. From June 1995. Eras: 1995-2006 and 2007-2026. Holds if all three are true:

1. CAGR is higher and maximum drawdown no worse in both eras.
2. In each era it beats the 95th percentile of 1,000 random controls: the same out-of-market spells, shuffled to random
   dates.
3. At least 18 of the 27 neighbours (gain 10/12/15%, below high 15/20/25%, wait 3/5/10 sessions) raise CAGR in both eras.

Descriptive only: return on blocked days, the share of random controls that beat the filter, and the return given up in
the largest rebounds that carried on.
