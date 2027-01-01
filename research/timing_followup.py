"""Entry 158 follow-up — is v20 better than v19, and the daily rule better than none, on every decision day? What made the month end lucky?

    python3 -m research.timing_followup 2007-2026      # or 1987-2006
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import half_guard as h, steps, timing as t
from research.sell_triggers import stats
from src.portfolio.daily_guard import GUARDED

KS = (-10, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 10, 15)


def job(a):
    """The books for a month in every regime depend on the day only, so all versions share them."""
    n, k = a; keep = {}; real = steps.forced
    steps.forced = lambda mod, s: keep.setdefault(0, real(mod, s)); R = t.ERA["AGG", n]["rets"].fillna(0.0)
    try: return k, {v: {x: t.ret(w, R) for x, w in t.weights((n, k, *v))[1].items()} for v in (("P1", 1), ("now", 1), ("P1", 0))}
    finally: steps.forced = real


if __name__ == "__main__":
    n = sys.argv[1]; t.ERA = h.load()
    with get_context("fork").Pool(4) as p: X = dict(p.map(job, [(n, k) for k in KS], chunksize=1))
    first = max(X[k]["P1", 1]["AGG"].index[0] for k in KS); s = lambda k, v, x: stats(X[k][v][x].loc[first:])
    print(n, "\nday    AGG v20            AGG v19 single line  AGG v20, no daily rule")
    for k in KS: print(f"{k:+4d}   " + "     ".join(f"{q['CAGR']:+6.1%} / {q['maxDD']:4.0%}" for q in (s(k, v, "AGG") for v in (("P1", 1), ("now", 1), ("P1", 0)))))
    for x in t.T:
        for lab, v in (("v20 less v19", ("now", 1)), ("daily rule less none", ("P1", 0))):
            d = [(s(k, ("P1", 1), x)["CAGR"] - s(k, v, x)["CAGR"], s(k, ("P1", 1), x)["maxDD"] - s(k, v, x)["maxDD"]) for k in KS]; print(f"  {x:4s} {lab:22s} return better on {sum(a > 0 for a, _ in d)} of {len(d)} days, average {np.mean([a for a, _ in d]) * 100:+.1f} points; worst fall shallower on {sum(b > 0 for _, b in d)}, average {np.mean([b for _, b in d]) * 100:+.1f}")
    Y = pd.DataFrame({k: (1 + X[k]["P1", 1]["AGG"].loc[first:]).groupby(lambda i: i.year).prod() - 1 for k in KS}) * 100; o = Y.drop(columns=0); print("\nAGG by year: month end, average of the other days, lowest, highest"); print(pd.DataFrame({"month end": Y[0], "others": o.mean(axis=1), "low": o.min(axis=1), "high": o.max(axis=1), "gap": Y[0] - o.mean(axis=1)}).round(0).astype(int).T.to_string())
    for k in KS: r = X[k]["P1", 1]["AGG"].loc[first:]; q = (1 + r).cumprod(); f = q / q.cummax() - 1; print(f"  {k:+d}: worst {f.min():.0%} on {f.idxmin().date()}", end=";")
    print()
