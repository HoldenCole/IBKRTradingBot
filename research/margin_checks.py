"""Entry 172, descriptive checks made after the result: loan sizes, episodes, 100% AGG, margin calls, interest today.

    python3 -W ignore -m research.margin_checks <weights file> [series.pkl]
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
import research.margin as m
from research.margin import *

m.SIZES = (.1, .15, .2, .25, .35, .5); EP = {"1990": ("1990-08", "1991-12"), "2001": ("2001-03", "2004-06"), "2008": ("2008-06", "2010-09"), "2020": ("2020-03", "2021-04"), "2022": ("2022-05", "2023-11")}


def agg(z):
    n, k = z; X = m.X; R = X["R"][n]; end = "2006-12-31" if n == N[0] else None; w = X["W"][n, k]["AGG"].fillna(0.0).loc[X["first"][n]:end]; r = pd.Series((w.values * R.loc[w.index, w.columns].values).sum(1) - COST * np.abs(np.diff(w.values, axis=0, prepend=w.values[:1])).sum(1), index=w.index); return z, ([stats(r)[q] for q in Q], r)


if __name__ == "__main__":
    m.X = pd.read_pickle(sys.argv[1]); c = closes(); m.F = spx(c); m.RF = {n: (q.load_all()[i] / 100 / 252).ffill().dropna() for n, q, i in ((N[0], x.P, "IRX"), (N[1], x.E, "^IRX"))}; m.Y10 = pd.read_csv("research/cache/tnx.csv", index_col=0, parse_dates=True).iloc[:, 0].dropna() / 100; m.WHEN = {k: m.WHEN[k] for k in ("A", "W", "D1")}; m.BUY = {}; Z = [(n, k) for n in N for k in KS]
    real = np.random.default_rng; m.np.random.default_rng = lambda s: real(s)
    with get_context("fork").Pool(4) as p: O = dict(p.imap_unordered(job, Z, chunksize=1)); G = dict(p.imap_unordered(agg, Z))
    av = lambda n, g: np.mean([g(O[n, k]) for k in KS], axis=0); f3 = lambda v: f"{v[0]:+.1%} / {v[1]:.1%} / {v[2]:.2f}"
    print("plan           ", " | ".join(f3(av(n, lambda o: o["base"][0])) for n in N)); print("100% Aggressive", " | ".join(f3(np.mean([G[n, k][0] for k in KS], axis=0)) for n in N))
    for v in ("A", "W", "D1"):
        for s in m.SIZES: print(f"{v:2s} {s:.0%} ", " | ".join(f3(av(n, lambda o: o[v, s]["me"])) for n in N))
    print("\nepisodes, from the window's start to its end: plan (worst fall inside) and with a 25% / 50% loan")
    for e, (a, b) in EP.items():
        n = N[0] if a < "2007" else N[1]; g = m.F.W.loc[a:]; a = g[g > 0].index[0]; q = m.F.W.loc[a:]; b = min(q[q == 0].index[0] if (q == 0).any() else q.index[-1], O[n, 0]["r"].index[-1]); seg = lambda y: (lambda z: (z.iloc[-1] - 1, (z / z.cummax().clip(lower=1) - 1).min()))((1 + y.loc[a:b].iloc[1:]).cumprod())
        print(e, a.date(), "to", b.date(), "  ".join(f"{l} {u:+.0%} ({w:.0%})" for l, (u, w) in (("plan", np.mean([seg(O[n, k]["r"]) for k in KS], axis=0)), *((f"{s:.0%}", np.mean([seg(O[n, k]["W", s]["y"]) for k in KS], axis=0)) for s in (.25, .5)))))
    import json; d = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
    if d:
        for b in ("HALF", "AGG"):
            w = d["next"]["books"][b]["above"]; q = sum(v * REQ.get(t, .25) for t, v in w.items()); print(f"January {b}: requirement {q:.0%} of holdings; fall that brings a margin call at a 25 / 50 / 100% loan:", [f"{1 - L / ((1 + L) * (1 - q)):.0%}" for L in (.25, .5, 1)])
    print("bill yield now", x.E.load_all()["^IRX"].dropna().iloc[-1]); pd.to_pickle({"O": {z: {"plan": O[z]["r"], "A": O[z]["A", .25]["y"], "W": O[z]["W", .25]["y"], "D1": O[z]["D1", .25]["y"]} for z in Z}, "AGG": {z: G[z][1] for z in Z}}, sys.argv[2])
