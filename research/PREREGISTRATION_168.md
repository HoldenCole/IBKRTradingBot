# Entry 168: half and half, all Aggressive after the S&P 500 falls to its 200-week average (written 2026-12-25, before any result)

User asked for it. Known beforehand, so not clean evidence: the touches since 1987 (1990, 2001, 2008, 2011, 2020, 2022) and how the four portfolios
did from the high to the line and in the year after (research/long_average_portfolios.py).

Base: half AGG, half MOD. The 200-week average is that of completed weeks plus the current close. Signals use the close and are traded at the next close.
- W1 100% AGG from the first close at or under the average until 12 months after the latest such close
- W2 100% AGG for 12 months from the first close back above the average after 20 or more sessions at or under it
- W3 100% AGG from the first close at or under the average until the S&P 500 is back at its old high

Same method as entries 164 and 165: matrix v21 inside each portfolio, 5 bp a side, eight decision days, 1987-2006 and 2007-2026, each against a fixed mix with
the same average AGG share. **A rule passes** if in both periods it has more return and a better Sortino, a worst fall no more than 1 point deeper, and its
average gain beats 95% of 500 circular shifts. Entry 165's B1 (beat 84%) is shown for comparison. The bar stays at 95%; a rule between 80 and 95% that is
better in both periods is called a lead, not a pass. The decision is the investor's.
