# A good way to swing SOXL: pre-registration (entry 125)

Written 2026-12-22 before any result below was computed. Nothing below may change after results are seen.

User direction: find a good way to swing SOXL. The account is small, always levered, and judged on absolute return.

## Benchmark

V3 of entry 121, now on paper: SPY and QQQ dip signals (2-day RSI below 10, and below the lower band or above the
200-day average), Growth or Reflation and not fragile, two half-size slots, all held in SOXL, out above the signal
index's 5-day average or after 10 days. 9 bp a side, idle cash earns nothing, 3x synthetic on SMH (entry 95 model).

Already known and not re-tested: holding SOXL on a trend rule, calls, rotation, dip rules on the fund itself
(entries 116 to 119), and the rebound filter (entry 124). C1 below is close to a version seen in entry 116.

## Candidates, each one change from the benchmark

- C1 chips' own dips: the signal and exit use SMH alone, one full slot.
- C2 three signals: SPY, QQQ and SMH dips, two half slots, all in SOXL.
- C3 agreement: a SPY or QQQ signal counts only if SMH's own 2-day RSI is also below 10.
- C4 size by volatility: each slot is multiplied by min(1, 40% / SMH's 20-day volatility) at entry.
- C5 chips' exit: out when SMH closes above its own 5-day average, or after 10 days.
- C6 chips' uptrend only: a signal counts only if SMH is above its 200-day average.
- C7 breakout swing (weeks, not days): buy SOXL with the full account when SMH closes at a 50-day high while the
  regime is Growth or Reflation; sell when it closes at a 20-day low.
- C8 half and half: half the account in the benchmark, half in C7, reset monthly.
- C9 all in: one full slot, first signal takes it (the deeper dip if both fire).

## Periods

A July 2000-2006, B 2007-2016, C 2017 to 30 November 2026 (December 2026 is left out: its trade is already known).
Holdout H, June 1995 to June 2000: S&P 500 and Nasdaq-100 index signals, 3x the chip index (^SOX) held. No SOXL swing
rule has been tested there. H was a chip bull market, so it checks for breakage more than for skill.

## Verdicts

- UPGRADE: higher CAGR and no worse maximum drawdown than the benchmark in A, B, C and H.
- HIGHER-RETURN OPTION: higher CAGR in A, B, C and H, and maximum drawdown no deeper than -60% in any of them.
- Otherwise no.

Nine candidates are tried, so one or two could look good by luck. For the benchmark and anything that earns a verdict:

1. Random control: 200 runs with random entry days at the same signal frequency, same gate, exits and sizing. CAGR over
   A to C must beat the 95th percentile. (Not for C7 or C8, which are not dip entries.)
2. Neighbours: RSI limit 5/10/15, longest hold 5/10/15. CAGR must stay above the benchmark at the same settings in at
   least 6 of 9.
3. Descriptive: the real SOXL from June 2011, and $1,000 plus $150 a month through it.

A candidate that earns a verdict but fails 1 or 2 is a lead, not an adoption.
