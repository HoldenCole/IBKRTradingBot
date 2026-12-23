# Entry 164: should the quadrant balances steer the split between Aggressive and Moderate? (written 2026-12-23, before any result)

User direction: "this and the odds should steer portfolio allocation". Entry 163 found that none of the readings passes as a forecast of the
scenarios, so the expectation is a small effect. This test asks the money question instead. Matrix v21 inside each portfolio, unchanged.

Each month the share in AGG (the rest in MOD) is set from the S&P 500 index codes on the decision day:

- O1 bear odds: 50% + 50% x (base bear odds - bear odds now) / 10 points, kept between 0 and 100%
- O2 rise odds (both rising scenarios): 50% + 50% x (rise odds now - base) / 10 points, same limits
- O3 both: 50% + 50% x (rise minus bear now - the same for the base) / 20 points, same limits
- O4 the codes themselves: AGG 100% when monthly cycle and trend both rise (1 or 2), 50% when one does, 0% when neither does
- O5 above zero: 100% when both monthly readings are above zero, 50% for one, 0% for none
- C control: 100% above the 200-day average, 0% below

Odds are those of the exact pair of monthly codes (fewer than 30 months: the number above zero), built from the other three of the four periods of
entry 163, pulled to the base with the weight of 12 months, so no period is judged with odds from itself.

Costs 5 bp a side on everything traded. Averages over the eight decision days of entry 160. Periods 1987-2006 and 2007-2026.

**A rule passes** if, against a fixed AGG/MOD mix with the same average AGG share in that period, on the eight-day average:
1. more return a year and a better Sortino in both periods;
2. a worst fall no more than 1 point deeper in both periods;
3. the gain in return, averaged over the periods, is higher than for 95% of 500 circular shifts of the same share series (month end only);
4. a bigger average gain in return than the control.

Also shown: half and half and 100% AGG. If a rule passes, it is offered for the live plan. If none does, the plan stays with a fixed split. The
decision is the investor's in both cases.
