"""Entry 168: half and half, all AGG after a fall to the 200-week average (PREREGISTRATION_168.md).

    python3 -W ignore -m research.step_up_200week <weights file from research.after_tax_days>
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import steer_split as s
from research.long_average import lines


def signals(c):
    w = lines(c).week; low = (c <= w) & w.notna(); v, b = c.values, low.values; n = len(c); on = {k: np.zeros(n, bool) for k in ("W1", "W2", "W3")}; until = back = -1; run = 0; hi = np.maximum.accumulate(v); goal = None
    for i in range(n):
        if b[i]: until = i + 252; run += 1; goal = goal or hi[i]
        else:
            if run >= 20: back = i + 252
            run = 0
        if goal and v[i] >= goal: goal = None
        on["W1"][i] = i < until; on["W2"][i] = i < back and not b[i] or (i < back); on["W3"][i] = goal is not None
    return pd.DataFrame(on, index=c.index)


if __name__ == "__main__":
    s.RULES = {"W1": "at the line, 12 months past the last touch", "W2": "back above the line, 12 months", "W3": "at the line, until the old high"}; s.X = pd.read_pickle(sys.argv[1]); s.c = s.closes(); G = signals(s.c); S = .5 + .5 * G.astype(float); s.shares = lambda k, e: S
    with get_context("fork").Pool(4) as p: O = dict(p.imap_unordered(s.job, sorted([(n, k) for n in s.N for k in s.KS], key=lambda z: z[1] != 0), chunksize=1))
    av = lambda n, f: np.mean([f(O[n, k]) for k in s.KS], axis=0); f3 = lambda v: f"{v[0]:+.1%} / {v[1]:.0%} / {v[2]:.2f}"
    for v in s.RULES:
        g = G[v].loc["1987":]; st = g.index[g & ~g.shift(1, fill_value=False)]; en = g.index[~g & g.shift(1, fill_value=False)]; print(f"\n{v} {s.RULES[v]}: on", ", ".join(f"{a:%b %Y} to {next((b for b in en if b > a), g.index[-1]):%b %Y}" for a in st)); ok, up = [], []
        for n in s.N: a, f = av(n, lambda o: np.array(o[v][1])), av(n, lambda o: np.array(o[v][2])); up.append(a[0] > f[0] and a[2] > f[2]); ok.append(up[-1] and a[1] > f[1] - .01); print(f"   {n} AGG {av(n, lambda o: o[v][0]):.0%}: {f3(a)} against fixed {f3(f)}, better on {sum(O[n, k][v][1][0] > O[n, k][v][2][0] for k in s.KS)} of 8 days")
        z = np.mean([O[n, 0][v, "luck"] for n in s.N], axis=0); me = np.mean([O[n, 0][v][1][0] - O[n, 0][v][2][0] for n in s.N]); q = (z < me).mean(); print(f"   month-end gain {me:+.2%}, beats {q:.0%} of shifts:", "PASS" if all(ok) and q > .95 else "lead" if all(up) and q > .8 else "no")
    print(); [print(f"{b:14s}", " | ".join(f3(av(n, lambda o: np.array(o[b]))) for n in s.N)) for b in ("half and half", "100% AGG")]
