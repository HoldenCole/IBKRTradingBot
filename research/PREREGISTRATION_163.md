# Entry 163: do the quadrant balances shift the odds of each scenario? (written 2026-12-23, before any result)

User direction: "we should use the quadrant balances to inform what the most likely scenario will be YoY and MoM". Read as: the S&P 500
scenario over the next year and the next month. Entries 84 to 87 already showed that the tool marks bottoms and does not call tops, so this
is not a fresh look at the same history. New here: whole scenario odds, scored out of sample against the plain base rate.

**Data.** S&P 500 daily closes from 1928, index state codes at every month end (weekly bars include the unfinished week, as in the tool).
Member balances are left out of the scoring: their history uses today's members.

**Scenarios, next 252 sessions** (as in entry 162): steady rise (+10% or more, never 10% off a high since the start), rise with a 10% fall,
going nowhere (between -10% and +10%, no 20% fall), bear (the rest).
**Scenarios, next 21 sessions:** up 2% or more, flat, down 2% or more. Also shown: the chance of being 5% or more under the start at some close.

**Readings.** Year: Y1 monthly cycle quadrant, Y2 monthly trend quadrant, Y3 both monthly readings above zero, one, or none, Y4 cycle and trend
quadrant together. Month: M1 weekly cycle quadrant, M2 weekly trend quadrant, M3 weekly stage (none, early, mature), M4 the same as Y3.
Control for both: the S&P 500 above or below its 200-day average.

**Odds.** For each reading, scenario counts in the training data, pulled towards the base rate with the weight of 12 months for the year and 24 for the
month. Four periods: 1930-1949, 1950-1986, 1987-2006, 2007-2026. Each is scored with odds built from the other three (months whose
window overlaps the scored period are dropped). Score: Brier skill, the improvement over the base rate from the same training data.

**A reading passes** if
1. its skill is above zero in 1987-2006, in 2007-2026 and in at least one of the two older periods;
2. its average skill is higher than 95% of 1,000 random circular shifts of the readings against the outcomes;
3. its average skill is higher than the control's.

Eight readings, so by luck alone part of one would clear the second bar. If none passes, the base rates stay in the 2027 plan, and today's odds
are shown as information. Nothing here trades in any case.
