"""Entry 158 — how much depends on the day the month is decided. See PREREGISTRATION_157.md.

    python3 -m research.timing [file to save the daily weights for the tax test]
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import half_guard as h, steps
from research.sell_triggers import COST, E, P, stats
from src.portfolio.daily_guard import GUARDED

GUARDED = {**GUARDED, "AGG": 0.25}      # entries 157-160 were run on matrix v20
N, T = steps.N, ("AGG", "MOD", "VAGG"); KS = (-10, -8, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15)
MIX = {"M1 four quarters, 0/5/10/15 days after": (0, 5, 10, 15), "M2 a fifth on each of the last 5 days": (-4, -3, -2, -1, 0), "M3 two halves, 0 and 10 days after": (0, 10)}
ERA = None; LEVEL = {}      # LEVEL: other versions of the daily rule, {name: share of the usual move at each close} (entry 160)


def weights(a):
    """Daily weights of every tier when the month is read and traded k trading days from its end. dial: P1 (v20) or now (v19)."""
    n, k, dial, guard = a; mod, sp, inf = (P, "VFINX", "GSCI") if n == N[0] else (E, "SPY", "DBC"); px = mod.load_all(); px = px[px[sp].notna()]; e = ERA["AGG", n]; R = e["rets"].fillna(0.0); C = {c: j for j, c in enumerate(R.columns)}
    s = px.shift(-k); F = steps.forced(mod, s); g, i = (steps.dials(s[x])[dial] for x in (sp, inf)); S = sorted(F["G"]["AGG"]); d = px.index; out = {}
    end = np.array([d.searchsorted(x + pd.offsets.MonthEnd(0), side="right") - 1 for x in S]) + k; keep = [j for j, p in enumerate(end) if 0 <= p < len(d)]; when = d[end[keep]]; mo = np.searchsorted(when.values, R.index.values, side="left") - 1; ok = mo >= 0
    c = e["c"]; b = (LEVEL[guard] if isinstance(guard, str) else (c < c.rolling(200).mean()).astype(float)).shift(1).reindex(R.index, method="ffill").fillna(0).values[ok, None]
    for t in T:
        M = np.zeros((2, len(keep), len(C)))
        for r, j in enumerate(keep):
            q = S[j]; y = q + pd.offsets.MonthEnd(0); u, v = float(g.loc[:y].iloc[-1]), float(i.loc[:y].iloc[-1])
            for lab, p in (("G", u * (1 - v)), ("R", u * v), ("S", (1 - u) * v), ("D", (1 - u) * (1 - v))):
                x = GUARDED[t] * bool(guard) if lab in "GR" else 0
                for f, w in F[lab][t][q].items(): M[0, r, C[f]] += p * w; M[1, r, C[f]] += p * w * (1 - x)
                for f, w in F["S"][t][q].items() if x else (): M[1, r, C[f]] += p * w * x
        out[t] = pd.DataFrame((1 - b) * M[0, mo[ok]] + b * M[1, mo[ok]], index=R.index[ok], columns=R.columns)
    return a, out


def ret(W, R): return (W * R.loc[W.index]).sum(axis=1) - COST * W.diff().abs().sum(axis=1)


if __name__ == "__main__":
    ERA = h.load(); jobs = [(n, k, "P1", 1) for n in N for k in KS] + [(n, 0, d, g) for n in N for d, g in (("now", 1), ("P1", 0))]
    with get_context("fork").Pool(4) as p: X = dict(p.map(weights, jobs, chunksize=1))
    txt = lambda s: f"{s['CAGR']:+6.1%} / {s['maxDD']:4.0%} / {s['Sortino']:.2f}"
    def ok(s, b): a, d = s["CAGR"] - b["CAGR"], s["maxDD"] - b["maxDD"]; return ((a > 0 and d >= -.01) or (d >= .03 and a >= -.005)) and s["Sortino"] > b["Sortino"]
    R = {n: ERA["AGG", n]["rets"].fillna(0.0) for n in N}
    for t in T:
        first = {n: max(X[n, k, "P1", 1][t].index[0] for k in KS) for n in N}; A = {(n, k): X[n, k, "P1", 1][t].loc[first[n]:] for n in N for k in KS}; s = {(n, k): stats(ret(A[n, k], R[n])) for n in N for k in KS}
        print(f"\n{t}: decided on one day, trading days from the month end")
        for k in KS if t == "AGG" else (0,): print(f"  {k:+4d}   " + "   ".join(txt(s[n, k]) for n in N))
        for n in N: c = pd.Series({k: s[n, k]["CAGR"] for k in KS}); f = pd.Series({k: s[n, k]["maxDD"] for k in KS}); near = c[[k for k in KS if abs(k) <= 5 and k]]; print(f"  {n}: single days {c.min():+.1%} ({c.idxmin():+d}) to {c.max():+.1%} ({c.idxmax():+d}), average {c.mean():+.1%}, spread (one s.d.) {c.std():.1%}; month end {c[0]:+.1%} ranks {int((c > c[0]).sum()) + 1} of {len(c)}; within 5 days average {near.mean():+.1%}; worst falls {f.min():.0%} to {f.max():.0%}")
        for lab, ks in MIX.items():
            m = {n: sum(A[n, k] for k in ks) / len(ks) for n in N}; q = {n: stats(ret(m[n], R[n])) for n in N}; v = "".join("Y" if ok(q[n], s[n, 0]) else "-" for n in N); z = {n: np.mean([s[n, k]["CAGR"] for k in ks]) for n in N}; print(f"  {lab:40s}" + "   ".join(txt(q[n]) for n in N) + f"   {v}{'  PASS' if v == 'YY' else ''}   average of its days " + " ".join(f"{z[n]:+.1%}" for n in N) + "   turnover a year " + " ".join(f"{m[n].diff().abs().sum().sum() / 2 / (len(m[n]) / 252):.1f}x" for n in N))
        print("  turnover a year, month end only: " + " ".join(f"{A[n, 0].diff().abs().sum().sum() / 2 / (len(A[n, 0]) / 252):.1f}x" for n in N))
    if len(sys.argv) > 1: pd.to_pickle({"X": {k: v for k, v in X.items() if k[1] in (0, 5, 10, 15, -4, -3, -2, -1)}, "R": R}, sys.argv[1])
