# Entries 157 and 158: taxes, and the day the month is decided (written 2026-12-23, before any result)

User direction: "yes, run the tax test and the month-end timing test". Matrix v20 with its daily guard, 5 bp a side,
1987-2006 (stand-ins) and 2007-2026. AGG is the live tier and decides; MOD and VAGG are reported.

## 157. What each portfolio keeps after tax, and what would keep more

Every purchase is a tax lot. Tax for a year is paid in the middle of the next April out of the account. Today's rules are
applied to both periods. Gains held a year or less are taxed as income, longer ones at the long-term rate; gold funds at the
collectibles rate; DBC, SCO and futures as 60% long-term and 40% short-term, marked at each year end; bond and bill interest as
income; stock dividends at the long-term rate. Losses offset gains and carry forward (the $3,000 a year against income is left
out). A loss is deferred when the same fund is bought within 30 days before or after (wash sale). At the end everything is sold and taxed.

- Main case: 24% income, 15% long-term, no state tax. High case: 32% plus 3.8% plus 5% state, 15% plus 3.8% plus 5%.
- Now: trade when the book changes or a holding is 5 points off at a month end; highest-cost lots sold first.
- For reference: oldest lots first; buy and hold SPY and QQQ; the single 10-month line (v19); no daily guard.

Ways to keep more, each alone, then those that pass together:
- a. sell the lots with the least tax first
- b. skip any change that would move under 10%, 20% or 30% of the account
- c. use a second, similar holding (QLD against half TQQQ and half QQQ, and so on) to avoid wash sales and to take losses of 5% or more at month ends
- d. Nasdaq futures instead of QLD and TQQQ, first at the same return, then at futures costs (0.4% a year over bills on the borrowed and the held part)

**Pass:** AGG keeps at least 0.25 points a year more after tax in both periods, with a worst fall no more than 1 point deeper.

## 158. The day the month is decided

The dials and every monthly signal are read on one other trading day, from 10 before to 15 after the month end, and the book
is changed at that close. This shows how much of the result is the luck of the date. Then, in parts:

- M1: a quarter of the account decided 0, 5, 10 and 15 trading days after the month end
- M2: a fifth decided on each of the last five trading days of the month
- M3: half at the month end, half 10 trading days later

**Pass** (as entry 154), for AGG in both periods: higher Sortino, and either more return with a worst fall no more than 1 point
deeper, or a worst fall at least 3 points shallower for at most 0.5 points a year less. Also reported: the spread of the
single-day results and where the month end sits in it. If the month end is above the average of its neighbours, the average is
the fairer estimate of what v20 will earn. A version that passes is then put through the tax test.
