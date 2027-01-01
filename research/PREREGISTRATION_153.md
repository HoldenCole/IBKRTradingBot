# Moving part of the Nasdaq holding into equal weight on a trigger: pre-registration (entry 153)

Written 2026-12-23 before any strategy result below was computed. Nothing below may change after results are seen.

User direction: switch from tech into equal weight when certain triggers hit, even a percentage.

## Already seen

Entry 152: full switches into ex-tech stocks on the Nasdaq-100's 10-month and 200-day averages and on the monthly relative trend all failed. Equal weight trails the Nasdaq in Growth months (entry 150). This is another look at the same history, so the bar is higher than in entry 152. Expectation: no.

## Data

RSP from 2003. Before that the average of the four largest French size deciles, chosen only because it follows RSP best (monthly correlation 0.98, 3.2% a year apart, returns 0.8 points a year higher, which favours the switch). It is used in the 1987-2006 era throughout. Chips: FSELX, then SMH from 2007.

## Triggers, read at each close, traded the next session, in Growth and Reflation months, only on the Nasdaq slice

- A: chips 20% or more below their one-year high while the S&P 500 is within 10% of its own. Off when chips are within 10% of theirs or the S&P 500 leaves the range.
- B: the Nasdaq-100 below its 200-day average while equal weight is above its own.
- C: equal weight ahead of the Nasdaq-100 by 5 points or more over 3 months. Off when it is no longer ahead.
- D: the Nasdaq-100 10% or more below its one-year high while equal weight is within 5% of its own. Off when the Nasdaq-100 is back within 5%.
- E: stretched: the Nasdaq-100 ahead of equal weight by 20 points or more over 12 months. Off below 10.

Shares moved: 25%, 50%, 100%. 50% decides; 25% and 100% must point the same way. Same leverage (2x equal weight, which cannot be bought); also shown with plain RSP at 1x, which can. Matrix v19 with its guard, 5 bp a side.

## Pass mark, AGG, 50%, both eras, at the close and one session late

1. Higher CAGR and maximum drawdown no more than 1 point deeper; or maximum drawdown at least 3 points smaller and CAGR no more than 0.5 points lower.
2. At the close, CAGR beats 95% of 500 random timings (the trigger shifted in time) in both eras.
3. The plain RSP version meets mark 1 too, otherwise there is nothing to trade.

Also shown: a fixed 25% and 50% in equal weight all the time, VAGG, share of days on, and each trigger today.
