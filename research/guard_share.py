"""Entry 147 — how much to sell below the 200-day average. See PREREGISTRATION_147.md.

    python3 -m research.guard_share [file to save the daily returns]
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import half_guard as h
from research.fast_crash import FALLS, fall, sim, yr
from research.sell_triggers import stats

N = ("1987-2006", "2007-2026"); TIERS = ("CONS", "MOD", "AGG", "VAGG"); SHARES = tuple(range(0, 101, 10)); LIVE = {"CONS": 100, "MOD": 50, "AGG": 50, "VAGG": 50}


def one(a):
    t, n, s, lag = a; return a, sim(h.ERA[t, n], "A" if s else "", lag, half=s / 100)


if __name__ == "__main__":
    h.ERA = h.load(); jobs = [(t, n, s, lag) for t in TIERS for n in N for s in SHARES for lag in (0, 1) if s or not lag]
    with get_context("fork").Pool(4) as p: R = dict(p.map(one, jobs, chunksize=2))
    for t in TIERS:
        for n in N: R[t, n, 0, 1] = R[t, n, 0, 0]
    if len(sys.argv) > 1: pd.to_pickle(R, sys.argv[1])
    for t in TIERS:
        st = {(n, s, l): stats(R[t, n, s, l]) for n in N for s in SHARES for l in (0, 1)}; gap = {s: yr(R[t, N[1], s, 0]) - yr(R[t, N[1], 0, 0]) for s in SHARES}; L = LIVE[t]; lim = -.30 * st[N[1], 0, 0]["CAGR"]
        first = {s: all(st[n, s, l]["CAGR"] >= st[n, L, l]["CAGR"] and st[n, s, l]["maxDD"] >= st[n, L, l]["maxDD"] for n in N for l in (0, 1)) for s in SHARES}
        print(f"\n{t} (live {L}%)  close 1987-2006, 2007-2026 | one session late | fast falls, average | worst year, years behind and ahead by a point")
        for s in SHARES:
            f = [fall(R[t, N[x[0] >= "2007"], s, 0], *x) for x in FALLS]; g = gap[s]; c = lambda n, l: f"{st[n, s, l]['CAGR']:+6.2%} / {st[n, s, l]['maxDD']:6.1%}"
            big = all(st[n, s, 0]["CAGR"] >= st[n, L, 0]["CAGR"] + .005 or st[n, s, 0]["maxDD"] >= st[n, L, 0]["maxDD"] + .02 for n in N); near = all(first[q] for q in (s - 10, s + 10) if q in first)
            fourth = min(st[n, s, 0]["maxDD"] for n in N) >= -.10 if t == "CONS" else g.min() >= min(lim, gap[L].min())
            print(f"  {s:3d}%  {c(N[0], 0)}  {c(N[1], 0)} | {c(N[0], 1)}  {c(N[1], 1)} | {' '.join(f'{x:+4.0%}' for x in f)}  {np.mean(f):+5.1%} | {g.min() * 100:+5.1f} ({g.idxmin() if s else '-'})  {int((g < -.01).sum())}/{int((g > .01).sum())} | marks " + ("live" if s == L else "".join("Y" if x else "-" for x in (first[s], big, near, fourth))))
