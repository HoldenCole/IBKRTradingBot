"""Entry 152 — two readings instead of one: tech, and everything else. See PREREGISTRATION_152.md.

    python3 -m research.tech_split
"""
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import half_guard as h
from research.fast_crash import FALLS, fall, sim, yr
from research.sell_triggers import COST, stats
from research.swing.data import CACHE, fetch_ohlc
from src.portfolio.daily_guard import GUARDED

N = ("1987-2006", "2007-2026"); T = ("MOD", "AGG", "VAGG"); K = ("T1", "T2", "T3", "T4", "T5"); LEV = {"NDX": 1, "NDX2": 2, "NDX3": 3, "QQQ": 1, "QLD": 2, "TQQQ": 3}; RSP = None
FR = pd.read_csv(CACHE / "french_xtech.csv", index_col=0, parse_dates=True); RF = pd.read_csv(CACHE / "french_rf.csv", index_col=0, parse_dates=True).iloc[:, 0]


def level(r): return (1 + r.fillna(0)).cumprod()


def me(s): return s.resample("ME").last().dropna()


def above(s): m = me(s); return (m > m.rolling(10).mean()).where(m.rolling(10).mean().notna())


def prep(e, n, alt_ret=None):
    """Adds ex-tech returns at 1x, 2x, 3x and the month-end and daily readings."""
    x = FR.xtech; x = pd.concat([x, RSP[RSP.index > x.index[-1]]]); R = e["rets"].copy(); hold = x if alt_ret is None else alt_ret; v = hold.reindex(R.index).fillna(0); rf = e["rf"]
    for k in (1, 2, 3): R[f"X{k}"] = v if k == 1 else k * v - (k - 1) * (rf + .01 / 252) - .0095 / 252
    q = level(R["NDX" if n == N[0] else "QQQ"]); X = level(x.reindex(R.index)); sp = level(R["VFINX" if n == N[0] else "SPY"]); ratio = q / X
    return {**e, "rets": R, "tech": above(q), "ex": above(X), "rel": above(ratio), "sp": above(sp), "day": ((q < q.rolling(200).mean()) & (X >= X.rolling(200).mean()))}


def look(s, st): v = s[s.index <= st + pd.offsets.MonthEnd(0)].dropna(); return bool(v.iloc[-1]) if len(v) else True


def swap(w): return {**{a: x for a, x in w.items() if a not in LEV}, **{f"X{LEV[a]}": x for a, x in w.items() if a in LEV}}


def safe(w, d):
    s = sum(x for a, x in w.items() if a in LEV); o = {a: x for a, x in w.items() if a not in LEV}
    for a, x in d.items(): o[a] = o.get(a, 0) + s * x
    return o


def book(e, k):
    out = {}
    for s, (q, w) in e["act"].items():
        if k == "T3" and q in "SD" and look(e["ex"], s): q, w = ("R", e["altR"][s][1]) if q == "S" else ("G", e["altG"][s][1])
        if q in "GR":
            if k in ("T1", "T3") and not look(e["tech"], s): w = swap(w)
            if k == "T2" and not look(e["rel"], s): w = swap(w)
            if k == "T5" and not look(e["tech"], s): w = safe(w, e["alt"][s][1])
        out[s] = (q, w)
    return out


def one(a):
    t, n, k, lag = a; e = ERA[t, n]
    if k != "T4": return a, sim({**e, "act": book(e, k)}, "A", lag, half=GUARDED[t])
    base, alt = (sim({**e, "act": b}, "A", lag, half=GUARDED[t]) for b in (e["act"], {s: (q, swap(w) if q in "GR" else w) for s, (q, w) in e["act"].items()}))
    S = sorted(e["act"]); i = np.searchsorted(np.array(S, dtype="datetime64[ns]"), base.index.values, side="left") - 1; sl = pd.Series([sum(x for b, x in e["act"][S[j]][1].items() if b in LEV) if e["act"][S[j]][0] in "GR" else 0 for j in i], index=base.index)
    on = e["day"].shift(1 + lag).reindex(base.index).fillna(False).astype(bool); return a, base.where(~on, alt) - (on != on.shift(1, fill_value=False)) * 2 * COST * sl


def table(tech, ex, mk, a, b):
    """Next month's return by month-end reading."""
    t, x = me(level(tech)).pct_change(), me(level(ex)).pct_change(); up = pd.DataFrame({"t": above(level(tech)), "x": above(level(ex)), "nt": t.shift(-1), "nx": x.shift(-1)}).dropna().loc[a:b]
    for lab, p, q in (("both up", 1, 1), ("only ex-tech up", 0, 1), ("only tech up", 1, 0), ("neither", 0, 0)):
        g = up[(up.t == p) & (up.x == q)]; print(f"   {lab:16s} n {len(g):3d}  tech {g.nt.mean() * 100:+.2f}% (up {(g.nt > 0).mean():.0%}, worst {g.nt.min():+.0%})  ex-tech {g.nx.mean() * 100:+.2f}% (up {(g.nx > 0).mean():.0%}, worst {g.nx.min():+.0%})  ex-tech minus tech {(g.nx - g.nt).mean() * 100:+.2f}, t {(g.nx - g.nt).mean() / (g.nx - g.nt).std() * len(g) ** .5:+.1f}")


def simple(a, b):
    f = FR.loc[a:b]; ix = f.index; rf = RF.reindex(ix).fillna(0); L = {c: above(level(FR[c])) for c in ("tech", "xtech", "market")}; mo = lambda s: s.astype(float).reindex(pd.date_range(s.index[0], s.index[-1], freq="D")).ffill().shift(1).reindex(ix).fillna(0) == 1
    t, x, m = (mo(L[c]) for c in ("tech", "xtech", "market")); H = {"market switch, tech": np.where(m, 1, 0), "T1": np.where(m, np.where(t, 1, 2), 0), "T3": np.where(m | x, np.where(t, 1, 2), 0), "T5": np.where(m & t, 1, 0), "tech always": np.ones(len(ix)), "ex-tech always": np.full(len(ix), 2)}
    for k, v in H.items():
        v = pd.Series(v, index=ix); r = f.tech.where(v == 1, f.xtech.where(v == 2, rf)) - (v != v.shift().fillna(v)) * 2 * COST; s = stats(r); print(f"   {k:20s} {s['CAGR']:+6.1%} / {s['maxDD']:4.0%} / {s['Sortino']:.2f}")


if __name__ == "__main__":
    from research.sell_triggers import E, P
    from research.mod_max import setup
    RSP = fetch_ohlc("RSP", "2003-01-01")["close"].pct_change(); era = setup(); ERA = h.load(); dia = fetch_ohlc("DIA", "2000-01-01")["close"].pct_change()
    for n in N:
        for t in T: ERA[t, n] = {**prep(ERA[t, n], n), "altG": era[n]["alt"]["G"][t], "altR": era[n]["alt"]["R"][t]}
    for t in T: ERA[t, "Dow"] = {**prep(ERA[t, N[1]], N[1], dia), "altG": era[N[1]]["alt"]["G"][t], "altR": era[N[1]]["alt"]["R"][t]}
    jobs = [(t, n, k, l) for t in T for n in N for k in ("", *K) for l in (0, 1)] + [("AGG", "Dow", k, 0) for k in K]
    with get_context("fork").Pool(4) as p: R = dict(p.map(one, jobs, chunksize=2))
    txt = lambda s: f"{s['CAGR']:+6.1%} / {s['maxDD']:4.0%} / {s['Sortino']:.2f}"; e = ERA["AGG", N[1]]; yrs = {}
    for n in N:
        g = [(s, q) for s, (q, _) in ERA["AGG", n]["act"].items()]; z = ERA["AGG", n]; print(n, "Growth or Reflation months", sum(q in "GR" for _, q in g), "| tech broken in", sum(q in "GR" and not look(z["tech"], s) for s, q in g), "| tech lagging in", sum(q in "GR" and not look(z["rel"], s) for s, q in g), "| growth off but ex-tech up", [str((s + pd.offsets.MonthEnd(1)).date())[:7] for s, q in g if q in "SD" and look(z["ex"], s)], f"| daily T4 on {z['day'].mean():.0%}")
    for t in T:
        print("\n" + t)
        for k in ("", *K):
            c = []
            for l in (0, 1):
                s = {n: stats(R[t, n, k, l]) for n in N}; b = {n: stats(R[t, n, "", l]) for n in N}; d = {n: (s[n]["CAGR"] - b[n]["CAGR"], s[n]["maxDD"] - b[n]["maxDD"]) for n in N}; A = all(x > 0 and y >= -.02 for x, y in d.values()); B = all(x >= -.005 and y >= .03 for x, y in d.values()); c.append(A or B)
                print(f"  {k or 'now':3s} {'late ' if l else 'close'} " + "   ".join(txt(s[n]) for n in N) + (f"   {'more return' if A else 'smaller falls' if B else 'no'}" if k else "") + ("" if l else "   falls " + " ".join(f"{fall(R[t, N[x[0] >= '2007'], k, 0], *x):+.0%}" for x in FALLS)))
    print("\nAGG since 2007 with the Dow as the ex-tech fund: " + "; ".join(f"{k} {txt(stats(R['AGG', 'Dow', k, 0]))}" for k in K))
    for n in N: print(f"\nAGG years {n}, points against now"); print(pd.DataFrame({k: (yr(R["AGG", n, k, 0]) - yr(R["AGG", n, "", 0])) * 100 for k in K}).assign(now=yr(R["AGG", n, "", 0]) * 100).round(0).astype(int).T.to_string())
    for a, b in (("1927-06", "1986-12"), ("1987-01", "2006-12"), ("2007-01", "2026-10")): print(f"\n{a} to {b}, next month by month-end reading"); table(FR.tech, FR.xtech, FR.market, a, b); simple(a, b)
    x = level(pd.concat([FR.xtech, RSP[RSP.index > FR.index[-1]]])); print("\nnow", {k: (round(float(me(s).iloc[-1] / me(s).tail(10).mean() - 1) * 100, 1), round(float(s.iloc[-1] / s.tail(200).mean() - 1) * 100, 1)) for k, s in {"ex-tech": x, "RSP": level(RSP), "QQQ": level(e["rets"].QQQ), "SPY": level(e["rets"].SPY), "XLK": level(e["rets"].XLK), "SMH": level(e["rets"].SMH)}.items()}, "(% from the 10-month, 200-day average)")
