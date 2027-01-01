"""Entry 160 — the daily 200-day rule on the Nasdaq-100 as well as the S&P 500. See PREREGISTRATION_160.md.

    python3 -m research.nasdaq_guard history      # and: replay
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import crash_replay as cr, half_guard as h, steps, timing as t
from research.sell_triggers import stats

KS = (-4, -2, -1, 0, 1, 5, 10, 15); N = t.N
under = lambda s: (s < s.rolling(200).mean()).astype(float)
V = {"now": lambda c, q: under(c), "N1": lambda c, q: np.maximum(under(c), under(q)), "N2": lambda c, q: under(q), "N3": lambda c, q: .5 * under(c) + .5 * under(q), "N4": lambda c, q: under(c) + under(q)}
LAB = {"now": "S&P 500 only (now)", "N1": "either index", "N2": "Nasdaq-100 only", "N3": "half for each", "N4": "a full share for each"}


def job(a):
    """Weights are a straight blend of the book with no move (A) and with the full move (B), so every version comes from two builds."""
    n, k = a; keep = {}; real = steps.forced; steps.forced = lambda mod, s: keep.setdefault(0, real(mod, s)); R = t.ERA["AGG", n]["rets"].fillna(0.0)
    try: A, B = t.weights((n, k, "P1", 0))[1], t.weights((n, k, "P1", "full"))[1]; same = t.weights((n, k, "P1", 1))[1] if k == 0 else None
    finally: steps.forced = real
    out = {}
    for x in t.T:
        a0, d, r = A[x].values, B[x].values - A[x].values, R.loc[A[x].index].values
        for v, L in t.LEVEL.items():
            if v == "full" or ("|control|" in v and not v.endswith(n)): continue
            b = L.shift(1).reindex(R.index, method="ffill").fillna(0).loc[A[x].index].values[:, None]; w = a0 + b * d; turn = np.r_[0, np.nansum(np.abs(np.diff(w, axis=0)), axis=1)]; out[v, x] = pd.Series(np.nansum(w * r, axis=1) - t.COST * turn, index=A[x].index)
            if same is not None and v == "now": z = same[x].values; gap = np.nanmax(np.abs(w - z)); assert gap < 1e-9 and (np.isnan(w) == np.isnan(z)).all(), (x, gap); print(n, x, f'fast method against the usual one: largest gap {gap:.0e}, blank days {int(np.isnan(w).any(axis=1).sum())}', flush=True)
    return a, out


def history():
    from research.swing.data import fetch_ohlc
    t.ERA = h.load(); c = t.ERA["AGG", N[0]]["c"]; q = fetch_ohlc("^NDX", "1985-10-01")["close"].dropna().reindex(c.index).ffill(); L = {v: f(c, q) for v, f in V.items()}; span = {N[0]: slice("1987-02", "2006-12"), N[1]: slice("2007-01", "2026-12")}
    print("share of days below its 200-day average: ", {n: f"S&P {L['now'].loc[s].mean():.0%}, Nasdaq {L['N2'].loc[s].mean():.0%}, both {(L['now'] * L['N2']).loc[s].mean():.0%}" for n, s in span.items()})
    L.update({f"{v}|late": L[v].shift(1) for v in V}); L.update({f"{v}|control|{n}": L["now"] * L[v].loc[s].mean() / L["now"].loc[s].mean() for v in V if v != "now" for n, s in span.items()}); L["full"] = L["now"] * 0 + 1; t.LEVEL = L
    with get_context("fork").Pool(4) as p: X = dict(p.map(job, [(n, k) for n in N for k in KS], chunksize=1))
    pd.to_pickle(X, sys.argv[2]) if len(sys.argv) > 2 else None
    first = {n: max(X[n, k]["now", "AGG"].index[0] for k in KS) for n in N}; S = {(n, k, *v): stats(r.loc[first[n]:]) for (n, k), z in X.items() for v, r in z.items()}
    avg = lambda n, v, x: {m: np.mean([S[n, k, v, x][m] for k in KS]) for m in ("CAGR", "maxDD", "Sortino")}; txt = lambda s: f"{s['CAGR']:+6.2%} / {s['maxDD']:6.1%} / {s['Sortino']:.2f}"
    def ok(s, b): a, d = s["CAGR"] - b["CAGR"], s["maxDD"] - b["maxDD"]; return ((a > 0 and d >= -.01) or (d >= .02 and a >= -.005)) and s["Sortino"] > b["Sortino"]
    for x in t.T:
        print(f"\n{x}: average of eight decision days, {N[0]} | {N[1]}")
        for v in V:
            a = {n: avg(n, v, x) for n in N}; b = {n: avg(n, "now", x) for n in N}; print(f"  {LAB[v]:24s}" + " | ".join(txt(a[n]) for n in N) + "   late " + " | ".join(txt(avg(n, v + "|late", x)) for n in N), end="")
            if v != "now": g = {n: avg(n, f"{v}|control|{n}", x) for n in N}; print("   control " + " | ".join(txt(g[n]) for n in N) + f"   mark 1 {''.join('Y' if ok(a[n], b[n]) else '-' for n in N)}  mark 2 {''.join('Y' if a[n]['Sortino'] > g[n]['Sortino'] else '-' for n in N)}   days with a shallower fall {[sum(S[n, k, v, x]['maxDD'] > S[n, k, 'now', x]['maxDD'] + .001 for k in KS) for n in N]}, more return {[sum(S[n, k, v, x]['CAGR'] > S[n, k, 'now', x]['CAGR'] for k in KS) for n in N]}", end="")
            print()
        print("  month end alone: " + "; ".join(f"{v} " + " | ".join(txt(S[n, 0, v, x]) for n in N) for v in V))
    print("\nswitches a year", {v: [round(float(L[v].loc[s].diff().abs().gt(0).sum() / (len(L[v].loc[s]) / 252)), 1) for s in span.values()] for v in V})
    for n in N: Y = pd.DataFrame({v: pd.concat([X[n, k][v, "AGG"].loc[first[n]:] for k in KS], axis=1).mean(axis=1) for v in V}); Y = ((1 + Y).groupby(Y.index.year).prod() - 1) * 100; print(f"\nAGG {n} by year, average of the days, points against now"); print(Y.drop(columns="now").sub(Y.now, axis=0).round(1).assign(now=Y.now.round(0)).T.to_string())


def replay():
    cr.ready(); cr.VERSIONS = V
    with get_context("fork").Pool(4) as p: X = dict(p.map(cr.play, [(k, l, u) for u in (0, 1) for k in cr.CRASH for l in cr.LAGS], chunksize=1))
    for x in ("AGG", "VAGG", "MOD"):
        for u in (0, 1):
            print(f"\n{x}, {'after a rally' if u else 'January portfolio'}: average worst fall over four start dates, then value at the end"); base = None
            for v in V: f = [np.mean([cr.low(X[k, l, u][v, x])[0] for l in cr.LAGS]) for k in cr.CRASH]; e = [np.mean([cr.low(X[k, l, u][v, x])[2][-1] - 1 for l in cr.LAGS]) for k in cr.CRASH]; print(f"  {LAB[v]:24s}" + "  ".join(f"{k[:4]} {a:4.0%}" for k, a in zip(cr.CRASH, f)) + f"   average {np.mean(f):.1%}   ends " + " ".join(f"{a:+.0%}" for a in e) + f"   average {np.mean(e):+.0%}")


SHARES = {"now": 1, "S0": 0, "S1.5": 1.5, "S2": 2, "S3": 3, "S4": 4}      # follow-up after the result: times the present share, S&P 500 only


def shares():
    """The present rule with a bigger share, picked up from a control in entry 160, so not a fresh test. MOD stops at twice, its whole part."""
    t.ERA = h.load(); c = t.ERA["AGG", N[0]]["c"]; u = under(c); L = {v: m * u for v, m in SHARES.items()}; L.update({f"{v}|late": L[v].shift(1) for v in SHARES}); L["full"] = u * 0 + 1; t.LEVEL = L
    with get_context("fork").Pool(4) as p: X = dict(p.map(job, [(n, k) for n in N for k in KS], chunksize=1))
    first = {n: max(X[n, k]["now", "AGG"].index[0] for k in KS) for n in N}; S = {(n, k, *v): stats(r.loc[first[n]:]) for (n, k), z in X.items() for v, r in z.items()}
    for x in t.T:
        print(f"\n{x}: share moved out below the S&P 500's 200-day average; average of eight decision days, {N[0]} | {N[1]}")
        for v, m in sorted(SHARES.items(), key=lambda q: q[1]):
            if x == "MOD" and m > 2: continue
            f = lambda k, v: " | ".join("{:+.1%} / {:.0%} / {:.2f}".format(*(np.mean([S[n, j, v, x][q] for j in k]) for q in ("CAGR", "maxDD", "Sortino"))) for n in N); print(f"  {m * t.GUARDED[x]:4.0%}  {f(KS, v)}   late {f(KS, v + '|late')}   month end {f((0,), v)}   better than now on, return {[sum(S[n, k, v, x]['CAGR'] > S[n, k, 'now', x]['CAGR'] for k in KS) for n in N]}, fall {[sum(S[n, k, v, x]['maxDD'] > S[n, k, 'now', x]['maxDD'] + .001 for k in KS) for n in N]}")
    for a, b in ((n, y) for n in N for y in ([("1987", "1996"), ("1997", "2006")] if n == N[0] else [("2007", "2016"), ("2017", "2026")])): print(f"  AGG {b[0]}-{b[1]}: " + "  ".join(f"{m * .25:.0%} {np.mean([stats(X[a, k][v, 'AGG'].loc[first[a]:].loc[b[0]:b[1]])['CAGR'] for k in KS]):+.1%} / {np.mean([stats(X[a, k][v, 'AGG'].loc[first[a]:].loc[b[0]:b[1]])['maxDD'] for k in KS]):.0%}" for v, m in sorted(SHARES.items(), key=lambda q: q[1])))


def share_replay():
    global V, LAB
    V = {v: (lambda c, q, m=m: m * under(c)) for v, m in SHARES.items()}; LAB = {v: f"{m:g} times the share" for v, m in SHARES.items()}; replay()


if __name__ == "__main__": globals()[sys.argv[1]]()
