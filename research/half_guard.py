"""Entry 145 — half of the daily 200-day guard on CONS, MOD and VAGG. See PREREGISTRATION_145.md.

    python3 -m research.half_guard [file to save the daily returns]
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research.fast_crash import FALLS, fall, sim, yr
from research.mod_max import setup
from research.sell_triggers import E, P, shrink, stats
from research.swing.data import fetch_ohlc

TIERS = ("CONS", "MOD", "VAGG"); OPT = {"none": 0.0, "half": 0.5, "full": 1.0}; ERA = None


def load():
    era = setup(); c = fetch_ohlc("^GSPC", "1985-01-01")["close"].dropna(); out = {}
    for n, mod, irx in (("1987-2006", P, "IRX"), ("2007-2026", E, "^IRX")):
        e = era[n]; rf = (mod.load_all()[irx] / 100 / 252).reindex(e["rets"].index).ffill().fillna(0.0)
        for t in TIERS + ("AGG",): out[t, n] = {"rets": e["rets"], "act": e["act"][t], "alt": e["alt"]["S"][t], "c": c, "rf": rf}
    return out


def one(a):
    t, n, o, lag = a; return a, sim(ERA[t, n], "A" if OPT[o] else "", lag, half=OPT[o])


def marks(r, b, t):
    """r, b: {era: returns} for the option and for no guard."""
    f = [(fall(r[n], *x), fall(b[n], *x)) for x in FALLS for n in r if x[0] >= n[:4] and x[1] <= n[-4:] + "-12-31"]; s = {n: stats(r[n]) for n in r}; q = {n: stats(b[n]) for n in b}; ok3 = True
    for n in r:
        rf = ERA[t, n]["rf"].reindex(b[n].index); w = shrink(b[n], rf, s[n]["CAGR"]); ctrl = stats(w * b[n] + (1 - w) * rf)["maxDD"]; ok3 &= s[n]["maxDD"] >= q[n]["maxDD"] - 1e-9 and s[n]["maxDD"] > ctrl
    x, y = (np.mean([v[i] for v in f]) for i in (0, 1)); m = "2007-2026"; gap = yr(r[m]) - yr(b[m]); lim = -.30 * q[m]["CAGR"]
    return s, f, gap, lim, (x >= y * 5 / 6 and sum(u > v + .001 for u, v in f) >= 3, min(s[n]["CAGR"] - q[n]["CAGR"] for n in r) >= -.005, bool(ok3), gap.min() >= lim)


if __name__ == "__main__":
    ERA = load(); N = ("1987-2006", "2007-2026"); jobs = [(t, n, o, lag) for t in TIERS for n in N for o in OPT for lag in (0, 1) if o != "none" or not lag]
    with get_context("fork").Pool(4) as p: R = dict(p.map(one, jobs, chunksize=1))
    if len(sys.argv) > 1: pd.to_pickle(R, sys.argv[1])
    for t in TIERS:
        B = {n: R[t, n, "none", 0] for n in N}; print(t)
        for o, lag in (("none", 0), ("half", 0), ("half", 1), ("full", 0), ("full", 1)):
            s, f, gap, lim, mk = marks({n: R[t, n, o, lag] for n in N}, B, t)
            print(f"   {o:5s}{'late ' if lag else 'close'} " + "  ".join(f"{s[n]['CAGR']:+6.2%} / {s[n]['maxDD']:6.1%} / {s[n]['Sortino']:.2f}" for n in N) + "  falls " + " ".join(f"{a:+4.0%}" for a, _ in f)
                  + ("" if o == "none" else f"  behind {int((gap < -.01).sum())}, ahead {int((gap > .01).sum())}, worst {gap.min() * 100:+.1f} ({gap.idxmin()}, limit {lim * 100:.1f})  marks {''.join('Y' if x else '-' for x in mk)}"))
    print("\nyears since 2007: no guard, then points gained or lost"); print(pd.DataFrame({f"{t} {o}": (yr(R[t, N[1], o, 0]) - (yr(R[t, N[1], "none", 0]) if o != "none" else 0)) * 100 for t in TIERS for o in OPT}).round(0).astype(int).T.to_string())
