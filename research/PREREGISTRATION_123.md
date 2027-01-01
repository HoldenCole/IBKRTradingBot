# The swing trade inside the main account, funded by selling the book or by margin: pre-registration (entry 123)

Written 2026-12-17 before any result below was computed. Nothing below may change after results are seen.

User direction: hold the regime model's book as usual; when the swing trade triggers, either sell part of the book to
fund it or use margin.

## Rule

The v9 book is held every day as the engines hold it. When the live swing plan's signal fires (SPY and QQQ dips,
Growth or Reflation, not fragile; exit above the 5-day average or after 10 days; two slots), each open slot buys a
3x fund (3x SPY or 3x QQQ, the entry 95 model, 9 bp a side) worth a fixed share `f` of the account.

- **A, sell the book:** the slots are funded by selling the book pro rata, so the book is scaled to (1 - open swing
  share) while a trade is on, and bought back when it closes; 9 bp a side on the book weight that moves.
- **B, margin:** the book stays whole and the slots are bought on margin, paying the 13-week bill plus 1.5% a year on
  the borrowed amount (IBKR Pro's rate for small balances, approximately).
- Slot size `f`: 25% and 50% of the account per slot.

Signals on SPY/QQQ from 2007 and on the S&P 500 / Nasdaq-100 indices (price only) for 1987-2006. Tiers MOD, AGG,
VAGG; eras 2007-2026 (`research/engine.py`) and 1987-2006 (`research/engine_pre2007.py`). 12 trials.

## Pass

A trial passes if, in both eras, CAGR and Sortino rise and the maximum drawdown is no more than 2 points worse than
the tier alone. Practical limits are reported, not modelled: margin requirements on 3x funds are high (IBKR applies
roughly three times the normal requirement), so variant B at 50% a slot may not be allowed in a small account.
A pass makes a candidate; matrix changes are the investor's decision.
