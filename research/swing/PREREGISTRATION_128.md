# Crash insurance on triggers, and getting out before major crashes: pre-registration (entry 128)

Written 2026-12-23 before any result below was computed. Nothing below may change after results are seen.

User direction: crash insurance for when certain triggers hit, or ways to get out before major crashes.

## Already seen

Entry 127 showed the live rule in 3x funds losing 53% on 19 October 1987, with its trades and prices for that week. The
triggers below were written knowing 1987, so 1987 is shown but cannot earn a verdict. The S&P 500 from 1928 to 1986 has
never been used for this plan and decides. Tight stops (entry 80) and monthly crash brakes (entries 6, 20, 50, 70) failed.

## Triggers, on the S&P 500 daily close, acted on at that close

- T1 down 4% or more over two sessions.
- T2 loss stop: the trade's own index closes 5% or more below its close on the day of the buy.
- T3 five-day realised volatility of 30% a year or more.
- T4 five-day fall beyond 3 sigma (60-day volatility ending 5 days earlier).
- T5 below the 200-day average.

## Getting out: 5 triggers x 2 actions = 10 trials

- OUT sell everything; no new buys while the trigger is on. (T2: no new buy of that index until it closes above its
  5-day average.)
- CUT hold one third of the normal amount (1x instead of 3x) for the rest of the trade, and for new buys while it is on.

Tested on the live 3x plan: A 2000-06, B 2007-16, C 2017 to 30 November 2026, X 1987-95. Holdouts H1 1928-49 and H2
1950-86: the S&P 500 signal alone, whole account in one slot, held in synthetic 3x S&P 500, no regime gate (its inputs do
not exist then), price returns only, bills at 2% before 1960. The SOXL version is shown for A to C.

## Insurance: 3 strikes x 2 rules = 6 trials, SPY puts at real bid and ask, 2 January 2008 to 12 December 2025

- Strikes nearest 5%, 10% and 15% below SPY. Expiry: the nearest at least 14 days away.
- ALWAYS bought with every swing trade; TRIGGER bought when T1, T3, T4 or T5 is on while a trade is open.
- Size: full cover, puts on 3 times the money in the trade. Bought at the ask, sold at the bid when the trade ends, $0.65
  a contract. Any size allowed in the main test; the cost of one real contract is shown against a $1,000 account.
- 1987 estimate: puts bought at the close on each trade's entry (ALWAYS), paying the average cost seen in 2008-2025, worth
  only their intrinsic value on 19 October. An estimate, because no 1987 quotes are available.

## The bar: beat simply betting smaller

Any protection costs return, and so does holding less. For each trial, the control is the plain plan scaled down to the
same CAGR (over A to C for exits, 2008-2025 for puts); a trial with a higher CAGR than the plan is compared with the plan
itself.

- Exits WORK if the worst 5-session loss and the maximum drawdown are both smaller than the control's in H1 and in H2,
  and the CAGR cost over A to C is 2 points a year or less.
- Puts WORK if the worst 5-session loss in 2008-2025 is no worse than the control's, the estimated 19 October 1987 loss is
  smaller than the control's, and the CAGR cost is 2 points a year or less.
- Anything that works is then checked on neighbours (T1 3/5%, T2 4/7%, T3 25/40%, T4 2.5/3.5, T5 150/250 days; put expiry
  at least 7 or 21 days). It must work on both, or it is a lead only.

Descriptive: every S&P 500 one-day fall of 6% or more since 1928: which triggers were on at the close before, how often
each trigger is on at all, and the S&P 500's next day and next five days after each trigger.

## Amendment before any result (2026-12-23)

A plumbing check on one ordinary day found a put quoted 0.00 bid, 1.76 ask in a thinly traded expiry. A quote is used only
if the ask is at most 3 times the bid plus $0.10. The expiry is the nearest at least 14 days away that has such a quote
within 2% of the wanted strike.
