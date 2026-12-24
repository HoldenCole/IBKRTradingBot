"""Entry 166 follow-up, descriptive only: 85% down as the trigger, and any day at 85% down or more.

    python3 -W ignore -m research.swing.soxl_down85_followup <file saved by study_soxl_down80>
"""
import sys

import numpy as np, pandas as pd
from research.swing.study_soxl_down80 import cases, trade

if __name__ == "__main__":
    q = pd.read_pickle(sys.argv[1])["q"]; d, p = q.index, q.values; s = q.rolling(200).mean().values; h = q.rolling(252, min_periods=1).max().values; dd = p / h - 1
    for cut in (.8, .85, .9):
        c = [x for x in cases(p, s, dd, h, cut, "X2") if d[x[0]].year < 2026]; f = np.array([v[-1] for *_, v in c]); print(f"first day {cut:.0%} down: {len(f)} cases, average {f.mean():.2f}x, middle {np.median(f):.2f}x, winners {(f > 1).sum()}")
        for i, j, v in c if cut == .85 else []:
            m = p[i:] / p[i]; k = int(np.argmax(m >= 2)) if (m >= 2).any() else None; print(f"   {d[i].date()} fell a further {(m[:k].min() if k else m.min()) - 1:.0%}, " + (f"doubled after {k / 21:.0f} months" if k else "never doubled") + f", result {v[-1]:.2f}x, low {v.min():.2f}x")
    print("\nany day 85% down or more, grouped by year (days with their own trade each)"); idx = [i for i in range(252, len(p)) if dd[i] <= -.85]; r = {i: trade(p, s, i, "X2", h[i])[0][-1] for i in idx}; dbl = lambda i, n: (p[i:i + n] / p[i] >= 2).any(); t = pd.DataFrame([(d[i], r[i], dbl(i, 252), dbl(i, 504), p[i:i + 504].min() / p[i] - 1) for i in idx], columns=["d", "x", "dbl1", "dbl2", "low2"])
    g = t.groupby(t.d.dt.year).agg(days=("x", "size"), avg=("x", "mean"), low=("x", "min"), high=("x", "max"), dbl1=("dbl1", "mean"), dbl2=("dbl2", "mean"), further=("low2", "mean")); print(g.round(2).to_string()); o = t[t.d.dt.year < 2026]; print(f"all days before 2026: n={len(o)} average {o.x.mean():.2f}x middle {o.x.median():.2f}x winners {(o.x > 1).mean():.0%} | average of the years {g[g.index < 2026].avg.mean():.2f}x | doubled within a year {o.dbl1.mean():.0%}, two years {o.dbl2.mean():.0%}")
    x = [i for i in range(len(p)) if d[i].year == 2026 and dd[i] <= -.85 and dd[i - 1] > -.85]; print("2026 crossings of 85%:", [(d[i].date().isoformat(), round(p[i] / p[-1], 3)) for i in x], "| price now vs high", round(dd[-1], 3), "| a double needs the fund at", f"{2 * p[-1] / h[-1] - 1:.0%} from the high")
