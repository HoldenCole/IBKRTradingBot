"""Entries 169 and 170 (PREREGISTRATION_169_170.md).

    python3 -W ignore -m research.way_down <weights file from research.after_tax_days>
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research.after_tax_days import KS, N
from research.long_average import lines
from research.scenario_odds import closes
from research.sell_triggers import COST, stats
from src.portfolio.trend_cycle import cycle, quadrants, trend

T = ("CONS", "MOD", "AGG", "VAGG"); HALF, AGG, MOD, CONS, VAGG = (np.array(x, float) for x in ((0, .5, .5, 0), (0, 0, 1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))
FALLS = {"1990": ("1990-07-16", "1990-10-10"), "2000-01": ("2000-03-24", "2001-03-12"), "2007-08": ("2007-10-09", "2008-03-07"), "2020": ("2020-02-19", "2020-03-12"), "2022": ("2022-01-03", "2022-09-30")}
WARN = {"D1": "20 sessions under the 200-day", "D2": "50-day under the 200-day", "D3": "10% under the high", "D4": "under a falling 200-day", "D5": "monthly cycle below zero", "D6": "monthly both falling, weekly trend < 0"}; Q = ("CAGR", "maxDD", "Sortino")


def state(c):
    """Window, above the 200-day, and the six warnings, all known at each close."""
    w = lines(c).week; low = (c <= w) & w.notna(); i = np.arange(len(c)); win = pd.Series(i - pd.Series(np.where(low, i, np.nan)).ffill().values < 252, index=c.index); s = c.rolling(200).mean(); u = c < s; me = c.groupby(c.index.to_period("M")).tail(1).iloc[:-1]; we = c.groupby(c.index.to_period("W-FRI")).tail(1)
    f = lambda x: x.reindex(c.index).ffill(); mc, mt, wt = f(quadrants(cycle(me))), f(quadrants(trend(me))), f(quadrants(trend(we)))
    d = {"D1": u.rolling(20).sum() == 20, "D2": c.rolling(50).mean() < s, "D3": c <= .9 * c.rolling(252).max(), "D4": u & (s < s.shift(21)), "D5": mc.isin([1, 4]), "D6": mc.isin([3, 4]) & mt.isin([3, 4]) & wt.isin([1, 4])}; return win, ~u, pd.DataFrame(d), low, w


def total(share, W, r): w = np.einsum("tp,tpf->tf", share, W); return (w * r).sum(1) - COST * np.abs(np.diff(w, axis=0, prepend=w[:1])).sum(1)


def job(z):
    n, k, part = z; R = X["R"][n]; end = pd.Timestamp("2006-12-31") if n == N[0] else R.index[-1]; F = [X["W"][n, k][p].fillna(0.0).loc[X["first"][n]:end] for p in T]; ix = F[2].index; r = R.loc[ix, F[2].columns].values; W = np.stack([f.reindex(columns=F[2].columns).fillna(0).values for f in F], 1); g = lambda s: [stats(x := pd.Series(total(s, W, r), index=ix))[q] for q in Q] + [x]
    at = lambda s, late=0: s.reindex(ix.union(s.index)).ffill().shift(1 + late).reindex(ix).fillna(False).astype(bool).values; mix = lambda m, a, b: np.where(m[:, None], a, b)
    def book(w, a): return mix(w, AGG, HALF) if a is None else mix(w, a, HALF)
    w, up = at(WIN), at(UP); out = {}; J = {"V1": (w, VAGG), "V2": (w, .5 * AGG + .5 * VAGG), "V3": (w & up, VAGG)}
    def v_books(v, m): b = np.broadcast_to(J[v][1], (len(ix), 4)); return mix(m, b, mix(w, AGG, HALF))
    mo = pd.factorize(ix.to_period("M"))[0]; first = np.r_[0, np.flatnonzero(np.diff(mo)) + 1]; rng = np.random.default_rng(169); sh = rng.integers(6, len(first) - 6, 500)[part::2] if part is not None else []
    if part in (None, 0): out["half"], out["W1"], out["W1 late"] = g(np.broadcast_to(HALF, (len(ix), 4))), g(mix(w, AGG, HALF)), g(mix(at(WIN, 1), AGG, HALF)); [out.__setitem__(t, g(np.broadcast_to(x, (len(ix), 4)))) for t, x in (("AGG", AGG), ("VAGG", VAGG), ("MOD", MOD), ("CONS", CONS))]
    for v in J:
        s = v_books(v, J[v][0]); q = s[:, 3].mean(); even = np.broadcast_to((1 - q) * mix(w, AGG, HALF) + q * VAGG, s.shape); out[v], out[v, "even"] = g(s), g(even); out[v, "late"] = g(mix(at(WIN & (UP if v == "V3" else True), 1), np.broadcast_to(J[v][1], s.shape), mix(at(WIN, 1), AGG, HALF)))
        if part is not None: base = s[:, 3]; out[v, "luck"] = [(lambda m: g((1 - m) * mix(w, AGG, HALF) + m * VAGG)[0] - out[v, "even"][0])(np.roll(base[np.minimum(first + 3, len(ix) - 1)], x)[mo][:, None]) for x in sh]
    for d in WARN:
        on = at(D[d]) & ~w; q = on[~w].mean()
        for t, b in (("a", MOD), ("b", CONS)):
            s = mix(w, AGG, mix(on, b, HALF)); even = mix(w, AGG, q * b + (1 - q) * HALF); v = d + t; out[v], out[v, "even"], out[v, "on"] = g(s), g(even), q; out[v, "late"] = g(mix(at(WIN, 1), AGG, mix(at(D[d], 1), b, HALF)))
            if part is not None: raw = at(D[d])[np.minimum(first + 3, len(ix) - 1)]; out[v, "luck"] = [(lambda m: g(mix(w, AGG, mix(m, b, HALF)))[2] - out[v, "even"][2])(np.roll(raw, x)[mo]) for x in sh]
    return z, out


if __name__ == "__main__":
    X = pd.read_pickle(sys.argv[1]); c = closes(); WIN, UP, D, LOW, L = state(c)
    print("PART A, S&P 500 since 1932: first day of each warning outside the window"); tch = [i for i in np.flatnonzero((WIN & ~WIN.shift(1, fill_value=False)).values) if c.index[i].year >= 1932]
    for d in WARN:
        o = (D[d] & ~WIN).values; st = [i for i in np.flatnonzero(o & ~np.r_[False, o[:-1]]) if c.index[i].year >= 1932]; keep = []; [keep.append(i) for i in st if not keep or i - keep[-1] > 63]; done = [i for i in keep if i + 252 < len(c)]; hit = [any(0 < t - i <= 252 for t in tch) for i in done]; gap = [L.iloc[i] / c.iloc[i] - 1 for i in done]; warned = [(lambda j: max(j) if j else None)([i for i in keep if 0 < t - i <= 252]) for t in tch]; ok = [(t, i) for t, i in zip(tch, warned) if i is not None and D[d].iloc[max(0, t - 5):t].any()]
        base = np.mean([WIN.iloc[i + 1:i + 253].any() for i in range(c.index.searchsorted(pd.Timestamp("1932")), len(c) - 253, 5) if not WIN.iloc[i]]); print(f"  {d} {WARN[d]:40s} {len(done):3d} warnings, line reached within a year {np.mean(hit):.0%} (any day {base:.0%}); still on at {len(ok)} of {len(tch)} touches, S&P then lost {np.median([c.iloc[t] / c.iloc[i] - 1 for t, i in ok]):.0%} (middle); on now: {bool(D[d].iloc[-1])}")
    print("  touches:", [f"{c.index[t]:%b %Y}" for t in tch], "| window on now:", bool(WIN.iloc[-1]))
    jobs = [(n, 0, i) for n in N for i in (0, 1)] + [(n, k, None) for n in N for k in KS if k]
    with get_context("fork").Pool(4) as p: O = dict(p.imap_unordered(job, jobs, chunksize=1))
    get = lambda n, k: O[(n, k, 0 if k == 0 else None)]; av = lambda n, v: np.mean([get(n, k)[v][:3] for k in KS], axis=0); f3 = lambda v: f"{v[0]:+.1%} / {v[1]:.0%} / {v[2]:.2f}"; luck = lambda v, j: (np.mean([O[n, 0, 0][v, "luck"] + O[n, 0, 1][v, "luck"] for n in N], axis=0) < np.mean([get(n, 0)[v][j] - get(n, 0)[v, "even"][j] for n in N])).mean()
    leg = lambda v, a, b: np.mean([(1 + get(N[0] if a < "2007" else N[1], k)[v][3].loc[a:b].iloc[1:]).prod() - 1 for k in KS]); print("\nreference"); [print(f"  {v:8s}", " | ".join(f3(av(n, v)) for n in N), "| high to line", " ".join(f"{e} {leg(v, *x):+.0%}" for e, x in FALLS.items())) for v in ("half", "W1", "W1 late", "MOD", "CONS", "AGG", "VAGG")]
    print("\n169: inside the window")
    for v, lab in (("V1", "all VAGG"), ("V2", "half AGG half VAGG"), ("V3", "VAGG above the 200-day, else AGG")):
        a, w, e = ([av(n, x) for n in N] for x in (v, "W1", (v, "even"))); q = luck(v, 0); ok = [all(x[0] > y[0] and x[2] > y[2] - .05 and x[1] > y[1] - .05 for x, y in zip(a, w)), all(x[0] > y[0] and x[2] > y[2] for x, y in zip(a, e)), q > .95]; print(f"  {v} {lab:34s}", " | ".join(f3(x) for x in a), "| even", " | ".join(f3(x) for x in e), f"| beats {q:.0%}", ok, "PASS" if all(ok) else "no", "| late", " | ".join(f3(av(n, (v, "late"))) for n in N))
    print("\n170: on the way down, MOD (a) or CONS (b)"); w1 = {e: leg("W1", *x) for e, x in FALLS.items()}
    for v in [d + t for d in WARN for t in "ab"]:
        a, e = ([av(n, x) for n in N] for x in (v, (v, "even"))); l = {k: leg(v, *x) for k, x in FALLS.items()}; q = luck(v, 2); ok = [all(x[0] > y[0] and x[2] > y[2] for x, y in zip(a, e)), sum(l[k] > w1[k] for k in l) >= 4, q > .95]; print(f"  {v} on {get(N[0], 0)[v, 'on']:.0%}/{get(N[1], 0)[v, 'on']:.0%}", " | ".join(f3(x) for x in a), "| even", " | ".join(f3(x) for x in e), f"| beats {q:.0%}", ok, "PASS" if all(ok) else "no", "| to line", " ".join(f"{x:+.0%}" for x in l.values()))
