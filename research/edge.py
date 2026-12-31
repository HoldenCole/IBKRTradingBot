"""Entry 177: month ends on the edge of the trend averages (PREREGISTRATION_177.md).

    python3 -W ignore -m research.edge <weights file from research.after_tax_days, for the check> <out>
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import half_guard as h, steps
from research.after_tax_days import KS, N
from research.margin import spx
from research.scenario_odds import closes
from research.sell_triggers import COST, E, P, stats

LAB = {"BASE": "the plan as it is", "B1": "1% beyond the average", "B2": "2% beyond the average", "A2": "mean of 2 month ends", "A3": "mean of 3 month ends", "C1": "at most 2 steps a month", "E1": "mean of 2, near the edge only", "T4": "bought in 4 weekly quarters"}
T, SHARE, LAGS = ("AGG", "MOD"), .5, 12


def dial(m, v):
    """One dial by month end under version v, from month-end closes."""
    A = pd.DataFrame({n: m.rolling(n).mean() for n in range(8, 13)}); D = A.rdiv(m, axis=0) - 1; raw = (D > 0).mean(axis=1).where(A.notna().all(axis=1)); last = raw.shift(1).fillna(raw)
    if v in ("B1", "B2"):
        x = int(v[1]) / 100; return pd.DataFrame({n: pd.Series(np.select([D[n] > x, D[n] < -x], [1.0, 0.0], np.nan), index=m.index).ffill().fillna((D[n] > 0).astype(float)) for n in A}).mean(axis=1).where(raw.notna())
    if v in ("A2", "A3"): return raw.rolling(int(v[1]), min_periods=1).mean().where(raw.notna())
    if v == "C1":
        out, s = [], np.nan
        for r in raw: s = r if s != s else s + np.clip(r - s, -.4, .4); out.append(s)
        return pd.Series(out, index=m.index)
    return raw.where(D[10].abs() >= .02, (raw + last) / 2) if v == "E1" else raw


def job(a):
    n, k = a; mod, sp, inf = (P, "VFINX", "GSCI") if n == N[0] else (E, "SPY", "DBC"); px = mod.load_all(); px = px[px[sp].notna()]; e = ERA["AGG", n]; R = e["rets"].fillna(0.0); C = {c: j for j, c in enumerate(R.columns)}
    s = px.shift(-k); F = steps.forced(mod, s); S = sorted(F["G"]["AGG"]); d = px.index; mc = {x: s[x].dropna().resample("ME").last() for x in (sp, inf)}
    end = np.array([d.searchsorted(x + pd.offsets.MonthEnd(0), side="right") - 1 for x in S]) + k; keep = [j for j, p in enumerate(end) if 0 <= p < len(d)]; when = d[end[keep]]; mo = np.searchsorted(when.values, R.index.values, side="left") - 1
    stop = pd.Timestamp("2006-12-31") if n == N[0] else R.index[-1]; ok = (mo >= 1) & (R.index >= FIRST[n]) & (R.index <= stop); ix = R.index[ok]; r = R.values[ok]; mo = mo[ok]; c = e["c"]
    b = (c < c.rolling(200).mean()).astype(float).shift(1).reindex(ix, method="ffill").fillna(0).values[:, None]; on = WIN.reindex(ix.union(WIN.index)).ffill().shift(1).reindex(ix).fillna(0).values[:, None]; ym = [S[j] + pd.offsets.MonthEnd(0) for j in keep]; res = {}
    B = {}
    for t in T:                                                            # every regime's book, above and below the 200-day
        for q in "GRSD":
            m = np.zeros((2, len(keep), len(C)))
            for i, j in enumerate(keep):
                x = SHARE if q in "GR" else 0
                for f, w in F[q][t][S[j]].items(): m[0, i, C[f]] += w; m[1, i, C[f]] += w * (1 - x)
                for f, w in F["S"][t][S[j]].items() if x else (): m[1, i, C[f]] += w * x
            B[t, q] = m
    def mixes(v): g, i = (pd.Series([float(z.loc[:y].iloc[-1]) for y in ym]).bfill().values for z in (dial(mc[sp], v), dial(mc[inf], v))); return {"G": g * (1 - i), "R": g * i, "S": (1 - g) * i, "D": (1 - g) * (1 - i)}
    def plan(p, m): M = {t: sum(p[q][None, :, None] * B[t, q] for q in "GRSD") for t in T}; W = {t: (1 - b) * M[t][0, m] + b * M[t][1, m] for t in T}; return W, on * W["AGG"] + (1 - on) * (.5 * W["AGG"] + .5 * W["MOD"])
    net = lambda W: (W * r).sum(1) - COST * np.abs(np.diff(W, axis=0, prepend=W[:1])).sum(1); since = np.arange(len(mo)) - np.maximum.accumulate(np.where(np.r_[True, mo[1:] != mo[:-1]], np.arange(len(mo)), 0))
    for v in LAB:
        p = mixes(v); W0, W = plan(p, mo)
        if v == "T4": f = np.minimum(1, (1 + since // 5) / 4)[:, None]; W = f * W + (1 - f) * plan(p, mo - 1)[1]
        if v == "BASE": base = W, plan(p, mo - 1)[1], p; res["check"] = max(float(np.abs(pd.DataFrame(W0[t], ix, R.columns).loc[:X["W"][n, k][t].index[-1]] - X["W"][n, k][t].fillna(0).reindex(ix)).max().max()) for t in T)
        y = pd.Series(net(W), index=ix); q = stats(y); res[v] = ([q[z] for z in ("CAGR", "maxDD", "Sortino")], np.abs(np.diff(W, axis=0)).sum() / 2 / (len(ix) / 252), y)
    W, L, p = base; A = pd.DataFrame({m: mc[sp].rolling(m).mean() for m in range(8, 13)}); D = A.rdiv(mc[sp], axis=0) - 1; rows = []; gr = lambda x: np.prod(1 + x) - 1; under = (c < c.rolling(200).mean()).astype(float); rf = e["rf"].reindex(ix).ffill().fillna(0).values; mix = np.array([p[q] for q in "GRSD"]).T
    for i in range(mo[0], mo[-1] + 1):
        z = np.flatnonzero(mo == i)
        if not len(z): continue
        g = D.loc[:ym[i]].iloc[-1]; rows.append(dict(i=i, date=when[i], start=z[0], near=g.abs().min(), under=float(under.asof(when[i])), move=np.abs(mix[i] - mix[i - 1]).sum() / 2, back=np.abs(mix[i] - mix[i - 2]).sum() / 2 if i > 1 else np.nan, new=gr((W[z] * r[z]).sum(1)), old=gr((L[z] * r[z]).sum(1))))
    m = pd.DataFrame(rows); m["undone"] = [any(np.abs(mix[j] - mix[i - 1]).sum() / 2 <= .2 for j in (i + 1, i + 2) if j < len(mix)) if mv >= .4 - 1e-9 else False for i, mv in zip(m.i, m.move)]
    y = net(W); st = m.start.values; go = []
    for j in range(len(m)):
        a0 = st[j]
        if a0 + 252 > len(y): break
        yy, cc = y[a0:a0 + 252], rf[a0:a0 + 252]; b1 = [st[j + z] - a0 if j + z < len(m) else 252 for z in (1, 2)]; w = next((z for z in range(7) if j + z < len(m) and (m.near[j + z] > .02 or z == 6)), 0); hold = st[j + w] - a0; third = np.zeros(252)
        for x in (0, *b1): e1 = np.r_[np.zeros(x), yy[x:]]; third += np.cumprod(1 + np.where(np.arange(252) < x, cc, e1)) / 3
        for name, eq in (("all at once", np.cumprod(1 + yy)), ("thirds", third), ("wait", np.cumprod(1 + np.where(np.arange(252) < hold, cc, yy)))): go.append(dict(date=m.date[j], near=m.near[j], under=m.under[j], how=name, ret=eq[-1] - 1, fall=(eq / np.maximum.accumulate(np.r_[1, eq])[1:] - 1).min(), wait=w))
    res["months"], res["go"] = m, pd.DataFrame(go); return a, res


if __name__ == "__main__":
    X = pd.read_pickle(sys.argv[1]); FIRST = X["first"]; ERA = h.load(); WIN = spx(closes()).W.astype(float)
    with get_context("fork").Pool(4) as p: O = dict(p.imap_unordered(job, [(n, k) for n in N for k in KS], chunksize=1))
    pd.to_pickle(O, sys.argv[2]); print("largest weight difference from the earlier engine:", {n: round(max(O[n, k]["check"] for k in KS), 6) for n in N})
    av = lambda n, v: np.mean([O[n, k][v][0] for k in KS], axis=0); f3 = lambda x: f"{x[0]:+.1%} / {x[1]:.0%} / {x[2]:.2f}"
    print("\nPART 1"); G = {n: pd.concat([O[n, k]["months"].assign(k=k) for k in KS]) for n in N}
    for n in N:
        m = G[n]; m["gain"] = m.new - m.old; m["edge"] = m.near <= .01
        for lab, q in (("edge", m[m.edge]), ("edge, under the 200-day", m[m.edge & (m.under > 0)]), ("other", m[~m.edge])): b = q[q.move >= .4 - 1e-9]; print(f"{n} {lab:24s} {len(q) / 8:4.0f} months a day; next month {q.new.mean():+.2%}, up {(q.new > 0).mean():.0%}, 1 in 20 worse than {q.new.quantile(.05):+.1%}; mix moved {q.move.mean():.0%}; moves of 40+ {len(b) / 8:.0f}, new book minus old {b.gain.mean():+.2%} a month, better {(b.gain > 0).mean():.0%}, worst {b.gain.min():+.1%}; undone within 2 months {b.undone.mean():.0%}, those {b[b.undone].gain.mean():+.2%}")
    print("\nPART 2")
    for v in LAB:
        ok = []; line = f"{v:5s}{LAB[v]:32s}"
        for n in N: a, b = av(n, v), av(n, "BASE"); win = sum(O[n, k][v][0][0] > O[n, k]["BASE"][0][0] for k in KS); ok.append(a[2] > b[2] and win >= 5 and ((a[0] >= b[0] and a[1] >= b[1] - .01) or (a[1] >= b[1] + .02 and a[0] >= b[0] - .003))); line += f" | {f3(a)} better on {win} of 8, turnover {np.mean([O[n, k][v][1] for k in KS]):.1f}x"
        print(line, "" if v == "BASE" else "PASS" if all(ok) else "no")
    print("\nPART 3")
    for n in N:
        g = pd.concat([O[n, k]["go"] for k in KS])
        for lab, q in (("edge starts, under the 200-day", g[(g.near <= .01) & (g.under > 0)]), ("edge starts", g[g.near <= .01]), ("all starts", g)):
            print(n, lab, f"{len(q) / 24:.0f} a day")
            for how, z in q.groupby("how"): print(f"    {how:12s} average {z.ret.mean():+.1%}, middle {z.ret.median():+.1%}, loses {(z.ret < 0).mean():.0%}, 1 in 20 worse than {z.ret.quantile(.05):+.1%}; fall middle {z.fall.median():.0%}, 1 in 20 {z.fall.quantile(.05):.0%}" + (f"; waited {z.wait.mean():.1f} months" if how == "wait" else ""))
