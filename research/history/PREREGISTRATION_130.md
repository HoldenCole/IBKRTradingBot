# A fixed list of market events, checked against history: pre-registration (entry 130)

Written 2026-12-23 before any forward return below was computed. Nothing below may change after results are seen.

User direction: pull out historical statistics such as "the S&P 500 rose 6.6% in four days, is still below its 200-day
average, and the four earlier cases all fell over 90 days", without data mining.

## Already seen

The dates (not the returns) of four-day rallies of 6.5% or more: 20 separate earlier cases since 1950 that ended below the
200-day average, using a 30-day gap. The quoted claim counts four, so it must use filters it does not state.

## The rule against mining

The list is fixed here. New events may be added later only with a date, and they count toward the number of tries. A story
in the news is checked by the same code and labelled "from the news", because it was chosen for being striking.

S&P 500 daily closes from December 1927. An event starts on its first day; days within 63 sessions of the previous start
belong to the same event.

| code | event | looser / tighter version |
|---|---|---|
| E1 | up 6%+ in four days, still below the 200-day average | 5 / 7% |
| E2 | up 3%+ in one day | 2.5 / 4% |
| E3 | down 3%+ in one day | 2.5 / 4% |
| E4 | down 6%+ in five days | 5 / 8% |
| E5 | first close below the 200-day average after 60+ days above | 40 / 90 days |
| E6 | first close above the 200-day average after 60+ days below | 40 / 90 days |
| E7 | 50-day average crosses below the 200-day | 40/180, 60/220 |
| E8 | 50-day average crosses above the 200-day | 40/180, 60/220 |
| E9 | first close 10%+ below the 252-day high | 8 / 12% |
| E10 | first close 20%+ below the 252-day high | 17 / 23% |
| E11 | first 252-day high in 120+ sessions | 90 / 180 |
| E12 | six down closes in a row | 5 / 7 |

## What is reported

Number of cases; median and average return and share positive after 5, 21, 63 (about 90 calendar days) and 252 sessions; and
the same for a control: for each case, days drawn at random from the same quarter-century and the same side of the 200-day
average. 4,000 draws.

## The label, on the 63-session average return against the control

- TOO FEW: under 12 finished cases. The numbers are shown, no conclusion is drawn.
- REAL DIFFERENCE: two-sided random-draw p below 5% after the Holm correction for 12 events, the same sign before and after
  1975, and the same sign for the looser and tighter version.
- HINT: uncorrected p below 10% and the same two sign checks.
- ORDINARY: everything else. The usual answer.

News claims get the same table plus a sweep of nearby definitions, to show whether the story survives a small change.
Every label is information. None trades.

## The BTIG claim

Sweep: rise 5, 5.5, 6, 6.5% in 3, 4 or 5 days; still below the 200-day average; with and without each of: 200-day average
rising over 21 days; within 10% of the 252-day high; 252-day high within the last 126 sessions. Shown: cases and the
63-session median and share positive, for every combination with at least one case.
