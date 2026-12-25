"""Entry 171: legging into AGG around the 200-week average (PREREGISTRATION_171.md).

    python3 -W ignore -m research.leg_in <weights file from research.after_tax_days>
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import steer_split as s
from research.after_tax_days import KS, N
from research.long_average import lines
from research.scenario_odds import closes
from research.sell_triggers import stats
from research.way_down import FALLS

LAB = {"W1": "all at once at the line", "L1": "thirds: touch, +1, +2 months", "L2": "thirds: line, 10%, 20% under", "L3": "L2, or all above the 200-day", "L4": "thirds: 10% above, line, 10% under", "L5": "half at line, half above the 200-day", "L6": "thirds: 10, 20, 30% off the high", "L7": "thirds: 20%, 10% above, line"}; Q = ("CAGR", "maxDD", "Sortino")


def held(b): i = np.arange(len(b)); return i - pd.Series(np.where(b, i, np.nan)).ffill().values < 252


def steps(c):
    """Share of the move from half to all AGG at each close."""
    v = c.values; w = lines(c).week.values; hi = c.rolling(252, min_periods=1).max().values; up = v >= c.rolling(200).mean().values; g = v / w - 1; g[np.isnan(g)] = 9; low = g <= 0; win = held(low); off = v <= .9 * hi; out = {k: np.zeros(len(v)) for k in LAB}; start = None; deep = 0.0; seen = False
    for i in range(len(v)):
        if not win[i]: start = None; continue
        if start is None: start, deep, seen = i, 0.0, False
        deep = min(deep, g[i]); seen |= up[i]; n = 1 + (deep <= -.1) + (deep <= -.2); out["W1"][i] = 1; out["L1"][i] = min(3, 1 + (i - start) // 21) / 3; out["L2"][i] = n / 3; out["L3"][i] = 1 if seen else n / 3; out["L5"][i] = 1 if seen else .5; out["L4"][i] = 1 if deep <= -.1 else 2 / 3
    ten, twenty = held((g <= .1) & off), held((g <= .2) & off); out["L4"] = np.where(win, out["L4"], ten / 3); out["L7"] = np.where(win, 1.0, np.where(ten, 2 / 3, twenty / 3)); out["L6"] = sum(held(v <= (1 - x) * hi) for x in (.1, .2, .3)) / 3; return pd.DataFrame(out, index=c.index)


def job(z):
    n, k, part = z; R = X["R"][n]; end = pd.Timestamp("2006-12-31") if n == N[0] else R.index[-1]; A, M = (X["W"][n, k][p].fillna(0.0).loc[X["first"][n]:end] for p in ("AGG", "MOD")); ix = A.index; r = R.loc[ix, A.columns].values; run = lambda x: pd.Series(s.run(A.values, M.values, r, pd.Series(x, index=ix)), index=ix); f = lambda x: [stats(x)[q] for q in Q]; at = lambda y, d: (.5 + .5 * y).reindex(ix.union(y.index)).ffill().shift(1 + d).reindex(ix).values; out = {}; mo = pd.factorize(ix.to_period("M"))[0]; first = np.r_[0, np.flatnonzero(np.diff(mo)) + 1]; sh = np.random.default_rng(171).integers(6, len(first) - 6, 500)
    for v in LAB:
        x = at(S[v], 0); y = run(x); out[v] = (f(y), f(run(np.full(len(ix), x.mean()))), f(run(at(S[v], 1))), x.mean(), y)
        if part is not None: b = x[np.minimum(first + 3, len(ix) - 1)]; out[v, "luck"] = [stats(run(np.roll(b, q)[mo]))["CAGR"] - out[v][1][0] for q in sh[part::2]]
    return z, out


if __name__ == "__main__":
    X = pd.read_pickle(sys.argv[1]); c = closes(); S = steps(c)
    with get_context("fork").Pool(4) as p: O = dict(p.imap_unordered(job, [(n, 0, i) for n in N for i in (0, 1)] + [(n, k, None) for n in N for k in KS if k], chunksize=1))
    get = lambda n, k: O[n, k, 0 if k == 0 else None]; av = lambda n, v, j: np.mean([get(n, k)[v][j] for k in KS], axis=0); f3 = lambda v: f"{v[0]:+.1%} / {v[1]:.1%} / {v[2]:.3f}"; W = [av(n, "W1", 0) for n in N]
    def seg(v, a, b): n = N[0] if a < pd.Timestamp("2007") else N[1]; y = [get(n, k)[v][4].loc[a:b].iloc[1:] for k in KS]; return np.mean([(1 + x).prod() - 1 for x in y]), np.mean([((1 + x).cumprod() / (1 + x).cumprod().cummax().clip(lower=1) - 1).min() for x in y])
    for v in LAB:
        a, e, l = ([av(n, v, j) for n in N] for j in (0, 1, 2)); luck = (np.mean([O[n, 0, 0][v, "luck"] + O[n, 0, 1][v, "luck"] for n in N], axis=0) < np.mean([get(n, 0)[v][0][0] - get(n, 0)[v][1][0] for n in N])).mean()
        ok = [all(x[2] > y[2] and ((x[0] >= y[0] and x[1] >= y[1] - .01) or (x[1] >= y[1] + .02 and x[0] >= y[0] - .003)) for x, y in zip(a, W)), all(x[0] > y[0] and x[2] > y[2] for x, y in zip(a, e)), bool(luck > .95)]
        print(f"{v} {LAB[v]:38s} AGG {av(N[0], v, 3):.0%}/{av(N[1], v, 3):.0%}  " + " | ".join(f3(x) for x in a) + "  fixed " + " | ".join(f3(x) for x in e) + f"  beats {luck:.0%}  late " + " | ".join(f3(x) for x in l) + ("" if v == "W1" else f"  {ok} {'PASS' if all(ok) else 'no'}"))
    print("\nfrom the high to 12 months after the first touch (worst fall)")
    for v in LAB: print(f"{v} " + "  ".join(f"{e} {seg(v, pd.Timestamp(a), pd.Timestamp(b) + pd.DateOffset(years=1))[0]:+.0%} ({seg(v, pd.Timestamp(a), pd.Timestamp(b) + pd.DateOffset(years=1))[1]:.0%})" for e, (a, b) in FALLS.items()))
    print("\nwhen each step was bought (share of the move held)")
    for v in LAB: d = S[v].loc["1987":]; ch = d[d.diff().fillna(0) != 0]; print(v, "; ".join(f"{i:%b %d %Y} {x:.0%}" for i, x in ch.items())[:900])
