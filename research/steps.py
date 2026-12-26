"""Entry 154, part 1 — the portfolios with graded dials instead of all or nothing. See PREREGISTRATION_154.md.

    python3 -m research.steps
"""
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import half_guard as h
from research.fast_crash import FALLS, fall, sim, yr
from research.sell_triggers import COST, E, P, stats
from src.portfolio.daily_guard import GUARDED
from src.regime.quadrant import Quadrant

N = ("1987-2006", "2007-2026"); T = ("MOD", "AGG", "VAGG"); Q = {"G": Quadrant.GROWTH, "R": Quadrant.REFLATION, "S": Quadrant.STAGFLATION, "D": Quadrant.DEFLATION}
LAB = {"P1": "five averages, 8 to 12 months", "P2": "by distance, -2% to +2%", "P3": "buy back in halves", "P4": "sell in halves", "P5": "guard grows with depth", "P6": "guard on five averages"}


def forced(mod, px):
    """{quadrant: {tier: {stamp: weights}}}: the book each tier would hold in every regime, month by month."""
    real, out = mod.quadrant_series, {}
    for k, q in Q.items():
        rec = {}
        def tf(t, st, lab, w): rec.setdefault(t, {})[st] = dict(w); return w
        mod.quadrant_series = lambda *a, _q=q, **kw: real(*a, **kw).map(lambda _: _q)
        try: mod.build(px, transform=tf)
        finally: mod.quadrant_series = real
        out[k] = rec
    return out


def dials(s):
    m = s.dropna().resample("ME").last(); on = {n: (m > m.rolling(n).mean()).astype(float).where(m.rolling(n).mean().notna()) for n in range(8, 13)}; g = m / m.rolling(10).mean() - 1; b = on[10]
    return {**{f"m{n}": on[n] for n in on}, "now": b, "P1": sum(on.values()) / 5, "P2": (np.round((g + .02) / .04 * 4) / 4).clip(0, 1), "P3": b * (.5 + .5 * b.shift(1).fillna(1)), "P4": np.maximum(b, .5 * b.shift(1).fillna(0)), "dist": g}


def run(a):
    t, n, k, lag = a; z = Z[n]; F, R, S = z["F"], z["R"], z["S"]; g, i = (z[d]["now" if k in ("P5", "P6") or (d == "infl" and k in ("P3", "P4")) else k] for d in ("growth", "infl")); C = {c: j for j, c in enumerate(R.columns)}; M = np.zeros((2, len(S), len(C)))
    for j, s in enumerate(S):
        pg, pi = float(g.loc[:s + pd.offsets.MonthEnd(0)].iloc[-1]), float(i.loc[:s + pd.offsets.MonthEnd(0)].iloc[-1])
        for lab, p in (("G", pg * (1 - pi)), ("R", pg * pi)):
            for c, x in F[lab][t][s].items(): M[0, j, C[c]] += p * x
            for c, x in F["S"][t][s].items(): M[1, j, C[c]] += p * x      # what the guard turns the growth part into
        for lab, p in (("S", (1 - pg) * pi), ("D", (1 - pg) * (1 - pi))):
            for c, x in F[lab][t][s].items(): M[:, j, C[c]] += p * x
    c = z["c"]; ma = {w: c.rolling(w).mean() for w in (150, 175, 200, 225, 250)}; sh = GUARDED[t]; d = c / ma[200] - 1
    b = (d < 0) * sh if k not in ("P5", "P6") else np.minimum(1, sh * np.select([d < -.06, d < -.04, d < -.02, d < 0], [3, 2, 1, .5], 0)) * pd.Series(1.0, index=c.index) if k == "P5" else sh * sum((c < x).astype(float) for x in ma.values()) / 5
    b = b.astype(float).shift(1 + lag).reindex(R.index, method="ffill").fillna(0).values; mo = np.searchsorted(np.array(S, dtype="datetime64[ns]"), R.index.values, side="left") - 1; ok = mo >= 0; W = (1 - b[ok, None]) * M[0, mo[ok]] + b[ok, None] * M[1, mo[ok]]
    return a, pd.Series((W * R.values[ok]).sum(1) - COST * np.abs(np.diff(W, axis=0, prepend=W[:1])).sum(1), index=R.index[ok])


def prepare(ERA, eras=N):
    """Fill Z, the inputs run() reads, for the eras asked for."""
    global Z; Z = {}
    for n, mod, sp, inf in ((N[0], P, "VFINX", "GSCI"), (N[1], E, "SPY", "DBC")):
        if n not in eras: continue
        px = mod.load_all(); e = ERA["AGG", n]; Z[n] = {"F": forced(mod, px), "R": e["rets"].fillna(0.0), "S": sorted(e["act"]), "c": e["c"], "growth": dials(px[sp]), "infl": dials(px[inf])}
    return Z


if __name__ == "__main__":
    ERA = h.load(); prepare(ERA)
    for n in N:
        e = ERA["AGG", n]; want = {s: q for s, (q, _) in e["act"].items()}; got = {s: {(1, 0): "G", (1, 1): "R", (0, 1): "S", (0, 0): "D"}[tuple(int(Z[n][d]["now"].loc[:s + pd.offsets.MonthEnd(0)].iloc[-1]) for d in ("growth", "infl"))] for s in Z[n]["S"]}; print(n, "months whose regime differs from the engine:", [str(s.date()) for s in want if want[s] != got[s]])
    KS = ["now", *LAB] + [f"m{i}" for i in range(8, 13)]; jobs = [(t, n, k, l) for t in T for n in N for k in KS for l in (0, 1) if t == "AGG" or k in LAB or k == "now"]
    with get_context("fork").Pool(4) as p: X = dict(p.map(run, jobs, chunksize=4))
    print("check against the standard engine:", {(t, n): f"{stats(X[t, n, 'now', 0])['CAGR']:+.2%} here, {stats(sim(ERA[t, n], 'A', 0, half=GUARDED[t]))['CAGR']:+.2%} there" for t in ("AGG",) for n in N})
    txt = lambda s: f"{s['CAGR']:+6.1%} / {s['maxDD']:4.0%} / {s['Sortino']:.2f}"
    def ok(s, b): a, d = s["CAGR"] - b["CAGR"], s["maxDD"] - b["maxDD"]; return ((a > 0 and d >= -.01) or (d >= .03 and a >= -.005)) and s["Sortino"] > b["Sortino"]
    for t in T:
        print("\n" + t)
        for k in KS if t == "AGG" else ["now", *LAB]:
            s = {(n, l): stats(X[t, n, k, l]) for n in N for l in (0, 1)}; m = "".join("Y" if ok(s[q], stats(X[t, q[0], "now", q[1]])) else "-" for q in s) if k in LAB else ""
            print(f"  {k:4s}{LAB.get(k, 'now' if k == 'now' else 'single average, ' + k[1:] + ' months'):32s}" + "   ".join(txt(s[n, 0]) for n in N) + "   late " + "   ".join(txt(s[n, 1]) for n in N) + f"   {m}{'  PASS' if m == 'YYYY' else ''}" + ("   falls " + " ".join(f"{fall(X[t, N[x[0] >= '2007'], k, 0], *x):+.0%}" for x in FALLS) if t == "AGG" else ""))
    for n in N: print(f"\nAGG {n}, points against now by year"); b = yr(X["AGG", n, "now", 0]); print(pd.DataFrame({k: (yr(X["AGG", n, k, 0]) - b) * 100 for k in LAB}).assign(now=b * 100).round(0).astype(int).T.to_string())
    z = Z[N[1]]; print("\nJanuary 2027 on today's prices: growth", {k: float(z["growth"][k].iloc[-1]) for k in ("now", "P1", "P2", "P3", "P4")}, "inflation", {k: float(z["infl"][k].iloc[-1]) for k in ("now", "P1", "P2")}, "distance", round(float(z["growth"]["dist"].iloc[-1]) * 100, 2))
