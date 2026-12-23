"""Entry 134, added after the results: attempts to break S1 (3x bonds in Stagflation) and S1 plus the 200-day guard."""
from concurrent.futures import ProcessPoolExecutor

import research.sell_triggers_followup as F
from research.sell_triggers import np, pd, stats
from research.swing.data import fetch_ohlc
from research.vagg_max import change, go, setup

era = setup(); base = {n: go(e) for n, e in era.items()}
s = lambda r: f"{stats(r)['CAGR']:+.1%} / {stats(r)['maxDD']:.0%}"
print("1. S1: Stagflation spells with bonds in an uptrend, return of the month's book now and with 3x bonds")
for n, e in era.items():
    a = go(e, ("S1",)); d = np.log1p(a) - np.log1p(base[n]); st = sorted(e["act"]); rows = []
    for i, x in enumerate(st):
        l, w = e["act"][x]
        if l == "S" and e["n"]["TLT"] in w:
            y = st[i + 1] if i + 1 < len(st) else a.index[-1]; k = (a.index > x) & (a.index <= y)
            if k.any(): rows.append((a.index[k][0].strftime("%Y-%m"), (1 + base[n][k]).prod() - 1, (1 + a[k]).prod() - 1))
    g = [q - p for _, p, q in rows]
    print(f"   {n}: {len(rows)} months, better in {sum(x > 0 for x in g)}; " + ", ".join(f"{m} {p:+.0%}/{q:+.0%}" for m, p, q in rows))
    print(f"      total gain {d.sum():+.2f} in logs; without the best month {d.sum() - max(np.log1p(q) - np.log1p(p) for _, p, q in rows):+.2f}, without the best three {d.sum() - sum(sorted((np.log1p(q) - np.log1p(p) for _, p, q in rows))[-3:]):+.2f}")
print("2. Costs of 0.20% a side: " + "; ".join(f"{lab} " + " | ".join(s(go(e, k, cost=.002)) for e in era.values()) for lab, k in (("now", ()), ("S1", ("S1",)), ("S1+P", ("S1", "P")))))
print("3. S1+P with other averages and a buffer before selling: CAGR change against VAGG now, at the close | one session late")
PX = fetch_ohlc("^GSPC", "1985-01-01")["close"]


def cell(job):
    k, w, b = job
    return [(stats(go({**e, "in": F.above(PX, w, b)}, k, lag))["CAGR"] - stats(base[n])["CAGR"]) * 100 for lag in (0, 1) for n, e in era.items()]


jobs = [(k, w, b) for k in (("S1", "P"), ("P",)) for w in (150, 175, 200, 225, 250) for b in (0, .01, .02)]
with ProcessPoolExecutor(4) as ex:
    out = list(ex.map(cell, jobs, chunksize=4))
for k in (("S1", "P"), ("P",)):
    r = [(j, o) for j, o in zip(jobs, out) if j[0] == k]; print(f"   {'+'.join(k)}")
    for (_, w, b), o in r:
        print(f"   {w}d, {b:.0%}: {o[0]:+.1f} {o[1]:+.1f} | {o[2]:+.1f} {o[3]:+.1f}")
    print(f"   higher return in both eras: {sum(min(o[:2]) > 0 for _, o in r)} of {len(r)} at the close, {sum(min(o[2:]) > 0 for _, o in r)} of {len(r)} one session late")
print("4. Rough after-tax return (30% short-term, 15% long-term): now, S1, S1+P")
for n, e in era.items():
    q = e["rets"].fillna(0.0); F.RV = {a: q[a].values for a in q}; F.RI = {d: i for i, d in enumerate(q.index)}; o = []
    for k, t in (((), None), (("S1",), None), (("S1",), e["in"])):
        f = lambda d: {x: (l, change(l, w, e["n"], k)) for x, (l, w) in d.items()}
        o.append(F.taxed(e["rets"], f(e["act"]), {a: f(v) for a, v in e["alt"].items()}, t))
    print(f"   {n}: " + ", ".join(f"{x:+.1%}" for x in o))
print("5. Path: worst day, worst calendar year, share of 3-year windows ahead of VAGG now")
for lab, k in (("now", ()), ("S1", ("S1",)), ("S1+P", ("S1", "P"))):
    for n, e in era.items():
        r = go(e, k); y = (1 + r).groupby(r.index.year).prod() - 1; W = lambda x: np.log1p(x).rolling(756).sum().dropna()
        print(f"   {lab:5s}{n}: {r.min():+.0%} on {r.idxmin().date()}, {y.min():+.0%} in {y.idxmin()}, {(W(r) > W(base[n])).mean():.0%}")
print("6. Real funds since March 2010 (TQQQ, TMF, ERX from its 2x start in April 2020)")
e = era["2007-2026"]; R = e["rets"].copy()
for t, a in (("TQQQ", "2010-02-12"), ("TMF", "2009-05-01"), ("ERX", "2020-04-01")):
    x = fetch_ohlc(t, "2009-01-01")["close"].pct_change(); R[t] = x.reindex(R.index).where(R.index >= a, R[t]).fillna(R[t])
for lab, k in (("now", ()), ("S1", ("S1",)), ("S1+P", ("S1", "P"))):
    print(f"   {lab:5s} model {s(go(e, k).loc['2010-03':])}   real {s(go(e, k, rets=R).loc['2010-03':])}   real, one session late {s(go(e, k, 1, rets=R).loc['2010-03':])}")
