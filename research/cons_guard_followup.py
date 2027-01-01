"""Entry 132, added after the results: what the 200-day trigger (T2) really does for CONS, and the plain cash alternative."""
from research.cons_guard import *  # noqa: F401,F403
from research.cons_guard import E, more, setup, show, stats, trial, run, np, pd

era = setup(); base = {n: run(e["rets"], e["act"], e["alt"])[0] for n, e in era.items()}; T = {n: trial(e, "T2")[0] for n, e in era.items()}
print("1. CONS's five worst falls, and the same dates with T2")
for n in era:
    b, t = base[n], T[n]
    print(f"   {n}: " + "; ".join(f"{d['peak'].date()} to {d['trough'].date()} {(1 + b.loc[d['peak']:d['trough']]).prod() - 1:+.1%} / {(1 + t.loc[d['peak']:d['trough']]).prod() - 1:+.1%}" for d in E.drawdown_episodes(b, 5)))
    print(f"      T2's own five worst: " + "; ".join(f"{d['peak'].date()} {d['depth']:+.1%}" for d in E.drawdown_episodes(t, 5)))
a, b = T["1987-2006"].loc["1988":], base["1987-2006"].loc["1988":]; print(f"   1988-2006 only: CONS {show(more(b))}\n                   T2   {show(more(a))}")
print("2. T2 one session later, and other lengths: CAGR / worst fall")
for lab, k in (("one session later", {"lag": 1}), *((f"{m}-day", {"n": m}) for m in (150, 175, 225, 250))):
    print(f"   {lab:18s}" + " | ".join(f"{stats(trial(e, 'T2', **k)[0])['CAGR']:+.1%} / {stats(trial(e, 'T2', **k)[0])['maxDD']:.1%}" for e in era.values()))
print("3. CONS with part of the money in bills")
for z in (1.0, .9, .8, .7):
    print(f"   {z:.0%} CONS: " + " | ".join(show(more(base[n] * z + (1 - z) * era[n]["rf"].reindex(base[n].index))) for n in era))
print("4. Losing calendar years, CONS then T2")
for n in era:
    y = lambda r: (1 + r).groupby(r.index.year).prod() - 1
    u, v = y(base[n]), y(T[n]); print(f"   {n}: " + ", ".join(f"{k} {u[k]:+.1%} / {v[k]:+.1%}" for k in u.index if u[k] < 0 or v[k] < 0))
print("5. Three-month bill yield now:", E.load_all()["^IRX"].dropna().iloc[-1].round(2), "%")
