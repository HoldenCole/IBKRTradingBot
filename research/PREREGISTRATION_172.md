# Entry 172: when does it make sense to use margin on the plan? (written 2026-12-25, before any result)

User direction: "let's test when it would make sense to use any of my margin". Known beforehand: entry 123 (margin for swing trades inside the book, 0 of 12), entries 20 and 122
(timing leverage failed), entries 168 to 171 (the plan and its episodes). Base: the plan, half AGG half MOD, all AGG from the 200-week touch until 12 months after the last one.

**The loan** costs the 3-month bill yield + 1.5% a year (IBKR Pro under $100,000), 5 bp a side on what it buys. Size: 25% or 50% of equity. It is set when the signal changes and at each
month start; in between the dollars owed stay fixed, so leverage rises in a fall, as it would in the account.

When to borrow (the loan buys more of the plan's own holdings):
- A always
- T1 S&P 500 at or above its 200-day average
- T2 S&P 500 above all five of its 8 to 12-month averages (168, 189, 210, 231, 252 days) and the 200-day
- W only in the 200-week window (all AGG)
- V the plan's own 60-day volatility is below its median so far; loan = median / volatility - 1, up to the size
- D1 the plan itself is 15% or more under its high, until a new high
- D2 the S&P 500 has closed 20% under its high, until a new high
- C the 10-year yield is above the loan rate (borrowing is cheap against long rates)
What else to buy with it (always on): G gold, B long Treasuries, K the Conservative portfolio.

Eleven ideas, two sizes, 22 trials. Method as in entries 168 to 171: matrix v21, eight decision days, 1987-2006 and 2007-2026, traded at the same close and shown one session late.

**Pass**, in both periods: (1) at least 1 point a year more than the plan, Sortino not lower, worst fall at most 3 points deeper; (2) for the timed rules, more return and Sortino than a
constant loan of the same average size, and a gain above 95% of 500 circular shifts; (3) more return than getting the same volatility WITHOUT a loan, by moving part of the plan into Very
Aggressive (2x and 3x funds, which borrow inside the fund); (4) no margin call. A call is counted when a day's equity is under the maintenance requirement: 25% of a normal ETF, 50% of a
2x fund, 75% of a 3x fund, 60% of a 2x inverse fund (FINRA Notice 09-53; IBKR may ask for more). With 22 trials a narrow win means little.
