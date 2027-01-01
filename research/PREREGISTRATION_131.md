# Daily sell triggers on the main portfolio, and getting back into the right book: pre-registration (entry 131)

Written 2026-12-23 before any result below was computed. Nothing below may change after results are seen.

User direction: research sell triggers; avoiding the downside is worth a lot, and then be rotated into the correct portfolio
on the upside. They remember an earlier experiment that cut the downside a lot.

## What the earlier experiments were

- The indices strategy (June 2026 spec, PORTFOLIOS.md menu): in only when the price is above its 50-day average and the
  50-day is above the 200-day, bills otherwise. QQQ -21% at worst against -53% held, +8.5% a year against +16.3%.
- The crash brake (August 2026): sell when SPY closes more than 5% below its 200-day average. Retracted: the benefit came
  from a one-day look-ahead. Getting back in early on a cross above the 200-day average also failed.

The indices rule was never put on top of the current model. That is the new question, with 1987-2006 as the second era.

## Triggers, daily, on the S&P 500 fund the model already uses

- U the indices rule: price above the 50-day and 50-day above the 200-day = in; else out.
- P price at or above the 200-day average.
- B5 out when the price is more than 5% below the 200-day; in again at or above the 200-day.
- X1 50-day above the 200-day. X2 20-day above the 200-day. X3 10-day above the 50-day.

## What happens, on MOD, AGG and VAGG (matrix v9)

The monthly regime is unchanged. In a Growth or Reflation month:

- CASH trigger out: the whole book goes to bills. Trigger in: back to that month's regime book.
- DEF trigger out: the tier's own Stagflation book (cash, conditional bonds, small shorts) instead of bills.
- BOTH as CASH, and also in a Stagflation or Deflation month with the trigger in: hold the matching upside book early
  (Reflation if commodities are in their uptrend at the last month end, Growth if not).

6 triggers x 3 actions = 18 trials. The state at a close sets the holdings from the next session. 5 bp a side on the value
traded, charged to the base model as well.

## Verdicts, on AGG, in both eras (1987-2006 and 2007 to 21 December 2026)

- CUTS THE DOWNSIDE: maximum drawdown at least 5 points smaller than the model's, smaller than the control's, and a CAGR
  cost of 2 points or less. The control is the model held at a smaller size with bills, scaled to the trial's CAGR (the
  model itself when the trial earns more).
- BETTER OUTRIGHT: also a higher CAGR than the model.
- Either verdict must also hold when every trade is made one session later, and on VAGG. If not, it is a lead only.

Descriptive: the triggers on the plain S&P 500, in or in bills, 1928-49, 1950-86, 1987-2006 and 2007-26; the indices rule
on QQQ at 1x, 2x and 3x against AGG; the model's four worst falls in each era and what each trigger did in them; switches
a year.
