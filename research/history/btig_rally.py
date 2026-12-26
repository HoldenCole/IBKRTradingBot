"""Entry 130 — the quoted 'four-day rally below the 200-day average' claim, swept across nearby definitions.

    python3 -m research.history.btig_rally
"""
from itertools import product

import numpy as np
import pandas as pd

from src.report.history_check import _sma, forward, prices, rally, starts, study

c = prices(); s200 = _sma(c, 200); hi = c.rolling(252).max()
rising = s200 > s200.shift(21); near = c / hi - 1 >= -0.10
since = pd.Series(np.arange(len(c)), index=c.index); last_hi = since.where(c >= hi).ffill(); recent = since - last_hi <= 126
f = forward(c, 63); rows = []
for x, d, a, b, r in product((.05, .055, .06, .065), (3, 4, 5), (0, 1), (0, 1), (0, 1)):
    m = rally(c, x, d) & s200.notna()
    for on, flt in ((a, rising), (b, near), (r, recent)):
        m = m & flt if on else m
    p = starts(m); q = p[~np.isnan(f[p])]
    if len(q):
        rows.append({"rise": x, "days": d, "rising200": a, "near high": b, "recent high": r, "n": len(q), "median": np.median(f[q]), "up": (f[q] > 0).mean(),
                     "cases": " ".join(str(z.date()) for z in c.index[q]) if len(q) <= 8 else "", "now": bool(len(p) and p[-1] >= len(c) - 5)})
R = pd.DataFrame(rows); pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 110)
k = study(c, rally(c, .065) & s200.notna())
print(f"Plain reading (up 6.5%+ in four days, still below the 200-day average): {k['n'][63]} finished cases since 1928; next 90 days average {k['mean'][63]:+.1%}, median {k['median'][63]:+.1%}, up {k['up'][63]:.0%}; similar days {k['base'][63]:+.1%}; p {k['p']:.2f}")
m = rally(c, .065) & s200.notna(); p = starts(m); p = p[~np.isnan(f[p])]; y = c.index[p].year
for lab, z in (("1928-1949", y < 1950), ("1950-1999", (y >= 1950) & (y < 2000)), ("2000 on", y >= 2000)):
    print(f"   {lab}: {z.sum()} cases, median {np.median(f[p[z]]):+.1%}, up {(f[p[z]] > 0).mean():.0%}")
print("   since 1950: " + ", ".join(f"{c.index[i].date()} {f[i]:+.0%}" for i in p if c.index[i].year >= 1950))
print(f"\nSweep: {len(R)} definitions with at least one case; median below zero in {(R['median'] < 0).mean():.0%}; every case negative in {(R.up == 0).sum()}")
for lab, z in (("no extra filter", R[(R["rising200"] + R["near high"] + R["recent high"]) == 0]), ("with one or more filters", R[(R["rising200"] + R["near high"] + R["recent high"]) > 0])):
    print(f"   {lab}: {len(z)} definitions, cases {z.n.min()} to {z.n.max()}, 90-day median {z['median'].min():+.1%} to {z['median'].max():+.1%}, share up {z.up.min():.0%} to {z.up.max():.0%}")
print("\nFour-day definitions that include today and have 1 to 8 earlier cases:")
z = R[R.now & (R.n <= 8) & (R.days == 4)]; print(z.drop(columns=["now"]).round(3).to_string(index=False) if len(z) else "   none")
print("\nDefinitions where every earlier case fell (any number of days):")
print(R[R.up == 0].drop(columns=["now"]).round(3).to_string(index=False))
