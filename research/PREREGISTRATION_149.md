# Moving from AGG to VAGG when the quadrant balances allow it: pre-registration (entry 149)

Written 2026-12-23 before any result below was computed. Nothing below may change after results are seen.

User context: leaning towards VAGG to start 2027 but worried about a crash. The rule was suggested to them the same day: stay in AGG, and hold VAGG only when the S&P 500's weekly trend is not in quadrant 4, the index is at or above its 200-day average, and the month is Growth.

## Already seen

Leverage timing failed in entries 20, 50, 70 and 122, mostly by reversing between eras. Entry 84: weekly trend declines last a median of 5 weeks, young ones are poor entries and mature ones good. Entry 85: quadrant balances as an exit added nothing. Expectation: no.

## Set-up

Matrix v19 with its live daily guard, both eras, 5 bp a side, S&P 500 price only. Weekly state from completed weeks only. A state known at a close earns from the next session.

- T1, as proposed: checked at every close.
- T2: the same, decided once at each month end for the whole month.
- T3: T1 with the weekly trend rising (quadrant 1 or 2) instead of not 4.
- C: Growth and above the 200-day average, without the quadrant balances. Shows what they add.

T1 decides. T2 and T3 are the only other trials.

## Pass mark, both eras, at the close and one session late

1. CAGR at least 1 point above AGG.
2. Maximum drawdown no more than 5 points deeper than AGG.
3. Against a fixed mix of AGG and VAGG with the same CAGR: smaller maximum drawdown and higher Sortino.
4. At the close, CAGR beats at least 90% of 1,000 random timings (the weekly signal shifted in time, everything else kept).

If 4 fails, the timing has no shown value and the choice is only about how much risk to hold.

## Descriptive

The four fast falls, months of -20% or worse, share of time in VAGG. Every past month end that looked like now (S&P 500 weekly trend in quadrant 4, monthly cycle and trend both in quadrant 3): the next month and next three months for AGG, VAGG and the index.
