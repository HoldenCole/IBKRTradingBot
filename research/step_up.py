"""Entry 165: half and half, all AGG for a year after a monthly bottom signal (PREREGISTRATION_165.md).

    python3 -m research.step_up <weights file from research.after_tax_days>
"""
import sys

import numpy as np, pandas as pd
from research import steer_split as s
from src.portfolio.trend_cycle import cycle, quadrants, trend


def shares(k, e):
    c = s.c; p = c.index.to_period("M"); last = np.flatnonzero(p[1:] != p[:-1]) + k; m = c.iloc[last[(last >= 0) & (last < len(c))]]; x, y = quadrants(cycle(m)), quadrants(trend(m)); up = lambda q: q.isin([2, 3])
    sig = pd.DataFrame({"B1": (y == 1) & (y.shift(1) == 4), "B2": up(x) & ~up(x.shift(1)) & x.shift(1).notna()}); SIG[k] = sig; return .5 + .5 * sig.astype(float).rolling(12, min_periods=1).max()


if __name__ == "__main__":
    SIG = {}; s.RULES = {"B1": "trend turns up", "B2": "cycle above zero"}; s.shares = shares; s.X = pd.read_pickle(sys.argv[1]); s.c = s.closes()
    from multiprocessing import get_context
    with get_context("fork").Pool(4) as p: O = dict(p.imap_unordered(s.job, sorted([(n, k) for n in s.N for k in s.KS], key=lambda z: z[1] != 0), chunksize=1))
    shares(0, 0); av = lambda n, f: np.mean([f(O[n, k]) for k in s.KS], axis=0); f3 = lambda v: f"{v[0]:+.1%} / {v[1]:.0%} / {v[2]:.2f}"
    for v in s.RULES:
        ok = []; print(v, s.RULES[v], "signals", [str(d)[:7] for d in SIG[0].index[SIG[0][v]] if d.year >= 1987])
        for n in s.N: a, f = av(n, lambda o: np.array(o[v][1])), av(n, lambda o: np.array(o[v][2])); ok.append(a[0] > f[0] and a[2] > f[2] and a[1] > f[1] - .01); print(f"   {n} AGG {av(n, lambda o: o[v][0]):.0%}: {f3(a)} against fixed {f3(f)}, better on {sum(O[n, k][v][1][0] > O[n, k][v][2][0] for k in s.KS)} of 8 days")
        z = np.mean([O[n, 0][v, "luck"] for n in s.N], axis=0); me = np.mean([O[n, 0][v][1][0] - O[n, 0][v][2][0] for n in s.N]); print(f"   month-end gain {me:+.2%}, beats {(z < me).mean():.0%} of shifts:", "PASS" if all(ok) and (z < me).mean() > .95 else "no")
