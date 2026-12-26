# Entry 160: should the daily 200-day rule watch the Nasdaq too? (written 2026-12-23, before any result)

User direction: "yes, test the daily rule on the Nasdaq too". Matrix v20. Now: when the S&P 500 is below its 200-day average, 25% of
AGG's Growth and Reflation part (MOD 50%, VAGG 15%) goes to the Stagflation book. The idea comes from entry 159, where the 2000
replay reacted late, so 2000 is not fresh evidence for it. Each version below changes only what sets the rule off:

- N1: either index below its own 200-day average, same share
- N2: the Nasdaq-100 only, same share
- N3: half the share for each index
- N4: a full share for each index, so 50% of AGG when both are below (MOD 100%, VAGG 30%)
- Control for each: the S&P 500 rule as now, with the share scaled so that the same amount is moved out on average

Read at the close, traded at that close, 5 bp a side. Because the month end was a lucky date (entry 158), results are the average over
eight decision days: 4, 2 and 1 before the month end, the month end, and 1, 5, 10 and 15 after. Periods 1987-2006 and 2007-2026.

**Pass**, for AGG, on the eight-day average in both periods:
1. higher Sortino, and either more return with a worst fall no more than 1 point deeper, or a worst fall at least 2 points shallower for at most 0.5 points a year less;
2. a better Sortino than its control;
3. in the crash replays, a shallower average worst fall than now over the five crashes, in the January case and in the case after a rally.

Also shown: MOD and VAGG, the month end alone, one session late, switches a year. Four versions, so one pass by luck is possible.
