# The swing signal as a lever-up / trim switch inside the matrix: pre-registration (entry 122)

Written 2026-12-17 before any result below was computed. Nothing below may change after results are seen.

User direction: the swing plan's signal could tell the main strategy when to lever up and when to trim.

## Rule

Only the Nasdaq leg of each cell changes (QQQ / QLD / TQQQ; NDX / NDX2 / NDX3 before 2007), one notch on a
1x / 2x / 3x ladder, never above 3x or below 1x. Every other asset and weight is the v9 matrix unchanged. Signals are
computed on the Nasdaq-100 (QQQ from 2007, the ^NDX index before) at each close and applied from the next day.

- **Lever up** one notch while the swing plan's dip rule would hold it: RSI(2) < 10 and (close below the lower
  Bollinger(20, 2) band or above the 200-day average); hold until the first close above the 5-day average or 10 days.
- **Trim** one notch while it is stretched, the mirror rule: RSI(2) > 90 and close above the upper band; until the
  first close below the 5-day average or 10 days.
- 9 bp a side on the weight that switches. Financing as in the engines (the levered funds already carry it).

Variants: up only, trim only, both. Tiers: MOD, AGG, VAGG (MOD's 1x leg can only go up; VAGG's 3x legs can only go
down). Eras: 2007-2026 (`research/engine.py`) and 1987-2006 (`research/engine_pre2007.py`).

## Pass

A variant passes for a tier if, in both eras, CAGR and Sortino rise and the maximum drawdown is no more than 2
points worse. Matrix changes are the investor's decision; a pass makes a candidate, nothing more.
