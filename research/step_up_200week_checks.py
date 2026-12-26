"""Entry 168, checks after the result: neighbours of W1, each episode on its own, and leaving episodes out (descriptive).

    python3 -W ignore -m research.step_up_200week_checks <weights file from research.after_tax_days>
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import steer_split as s
from research.sell_triggers import stats


def on(c, weeks, hold, skip=()):
    p = c.index.to_period("W-FRI"); l = c.groupby(p).last().rolling(weeks - 1).sum().shift(1); w = (p.map(l).astype(float).values + c.values) / weeks; b = c.values <= w; last = pd.Series(np.where(b, np.arange(len(c)), np.nan)).ffill().values; g = pd.Series(np.arange(len(c)) - last < hold, index=c.index)
    for a, z in skip: g.loc[a:z] = False
    return g


def job(z):
    n, k = z; R = s.X["R"][n]; end = pd.Timestamp("2006-12-31") if n == s.N[0] else R.index[-1]; A, M = (s.X["W"][n, k][p].fillna(0.0).loc[s.X["first"][n]:end] for p in ("AGG", "MOD")); r = R.loc[A.index, A.columns].values; ix = A.index; run = lambda x: s.run(A.values, M.values, r, pd.Series(x, index=ix)); out = {}
    for v, g in V.items():
        x = (.5 + .5 * g.astype(float)).reindex(ix.union(g.index)).ffill().shift(1).reindex(ix).values; a, f = (stats(pd.Series(run(q), index=ix)) for q in (x, np.full(len(ix), x.mean()))); out[v] = np.array([a["CAGR"], a["maxDD"], a["Sortino"], f["CAGR"], f["maxDD"], f["Sortino"], x.mean()])
    out["paths"] = {q: pd.Series(run(np.full(len(ix), w)), index=ix) for q, w in (("AGG", 1.0), ("HALF", .5))}; return z, out


if __name__ == "__main__":
    s.X = pd.read_pickle(sys.argv[1]); c = s.closes(); E = {"1990": ("1990-10", "1991-12"), "2001-05": ("2001-03", "2005-09"), "2008-12": ("2008-03", "2012-11"), "2020": ("2020-03", "2021-05"), "2022": ("2022-09", "2023-11")}
    V = {f"{w} weeks, {h // 21} months": on(c, w, h) for w in (150, 175, 200, 225, 250) for h in ((252,) if w != 200 else (63, 126, 252, 378, 504))} | {f"without {e}": on(c, 200, 252, [z]) for e, z in E.items()}
    with get_context("fork").Pool(4) as p: O = dict(p.map(job, [(n, k) for n in s.N for k in s.KS], chunksize=1))
    print(f"{'':24s}{'1987-2006: rule | fixed | gain':44s}2007-2026: rule | fixed | gain")
    for v in V: m = [np.mean([O[n, k][v] for k in s.KS], axis=0) for n in s.N]; print(f"{v:24s}" + "".join(f"{a[0]:+.1%} / {a[1]:.0%} | {a[3]:+.1%} / {a[4]:.0%} | {a[0] - a[3]:+.2%}{'':8s}" for a in m))
    print("\neach episode while the rule is on, average of eight days: total return and worst fall"); g = on(c, 200, 252)
    for e, (a, z) in E.items():
        n = s.N[0] if a < "2007" else s.N[1]; d = g.loc[a:z]; d = d.index[d]; q = {t: [O[n, k]["paths"][t].loc[d[0]:d[-1]].iloc[2:] for k in s.KS] for t in ("AGG", "HALF")}; dd = lambda x: ((1 + x).cumprod() / (1 + x).cumprod().cummax().clip(lower=1) - 1).min()
        print(f"  {e:8s}{d[0]:%b %Y} to {d[-1]:%b %Y}  " + "  ".join(f"{t} {np.mean([(1 + x).prod() - 1 for x in q[t]]):+.0%} (fall {np.mean([dd(x) for x in q[t]]):.0%})" for t in q) + f"  S&P {c[d[-1]] / c[d[0]] - 1:+.0%} (lowest {c.loc[d[0]:d[-1]].min() / c[d[0]] - 1:.0%})")
