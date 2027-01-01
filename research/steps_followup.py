"""Entry 154, follow-up on P1, chosen after seeing it (so evidence, not a new pass). 

    python3 -m research.steps_followup
"""
import numpy as np, pandas as pd
from multiprocessing import get_context
from research import half_guard as h, steps as s
from research.sell_triggers import COST, E, P, stats
from research.fast_crash import yr
from research.swing.data import CACHE
from src.portfolio.daily_guard import GUARDED

SETS = {"8-12": range(8, 13), "9-11": range(9, 12), "7-13": range(7, 14), "6-14": range(6, 15), "8,10,12": (8, 10, 12), "10,11,12": (10, 11, 12)}


def frac(p, ns): m = p.dropna().resample("ME").last(); return sum((m > m.rolling(n).mean()).astype(float) for n in ns) / len(ns)


def turnover(t, n, k):
    """Share of the account sold a year from the monthly change of book, guard left out."""
    z = s.Z[n]; prev, tot = {}, 0
    for st in z["S"]:
        g, i = (float(z[d][k].loc[:st + pd.offsets.MonthEnd(0)].iloc[-1]) for d in ("growth", "infl")); w = {}
        for lab, p in (("G", g * (1 - i)), ("R", g * i), ("S", (1 - g) * i), ("D", (1 - g) * (1 - i))):
            for c, x in z["F"][lab][t][st].items():
                if p: w[c] = w.get(c, 0) + p * x
        tot += sum(abs(w.get(c, 0) - prev.get(c, 0)) for c in set(w) | set(prev)) / 2 if prev else 0; prev = w
    return tot / (len(z["S"]) / 12)


if __name__ == "__main__":
    A = h.load(); s.Z = {}
    for n, mod, sp, inf in ((s.N[0], P, "VFINX", "GSCI"), (s.N[1], E, "SPY", "DBC")):
        px = mod.load_all(); e = A["AGG", n]; g, i = s.dials(px[sp]), s.dials(px[inf])
        for k, v in SETS.items(): g[k], i[k] = frac(px[sp], v), frac(px[inf], v); g["g " + k], i["g " + k] = g[k], i["now"]; g["i " + k], i["i " + k] = g["now"], i[k]
        s.Z[n] = {"F": s.forced(mod, px), "R": e["rets"].fillna(0.0), "S": sorted(e["act"]), "c": e["c"], "growth": g, "infl": i}
    ks = ["now", *SETS, "g 8-12", "i 8-12"]; jobs = [(t, n, k, 0) for t in ("AGG", "VAGG", "MOD") for n in s.N for k in ks + (["m8", "m9", "m11", "m12"] if t == "AGG" else [])]
    with get_context("fork").Pool(4) as p: X = dict(p.map(s.run, jobs, chunksize=4))
    txt = lambda q: f"{q['CAGR']:+6.2%} / {q['maxDD']:6.1%} / {q['Sortino']:.2f}"
    for t in ("AGG", "VAGG", "MOD"):
        print(t)
        for k in ks: print(f"  {k:10s}" + "   ".join(txt(stats(X[t, n, k, 0])) for n in s.N))
    for n in s.N:
        d = {k: X["AGG", n, k, 0] for k in ("now", "8-12", "m8", "m9", "m11", "m12")}; half = lambda r: [round((stats(x)["CAGR"]) * 100, 1) for x in (r.iloc[:len(r) // 2], r.iloc[len(r) // 2:])]; diff = d["8-12"] - d["now"]; m = diff.resample("ME").sum(); m = m[m != 0]
        print(n, "average of the five singles", f"{np.mean([stats(d[k])['CAGR'] for k in ('now', 'm8', 'm9', 'm11', 'm12')]):+.1%}", "| CAGR by half: now", half(d["now"]), "steps", half(d["8-12"]), f"| months different {len(m)}, steps better in {(m > 0).mean():.0%}, t {diff.mean() / diff.std() * len(diff) ** .5:.1f}", "| years ahead", int((yr(d['8-12']) - yr(d['now']) > .01).sum()), "behind", int((yr(d['8-12']) - yr(d['now']) < -.01).sum()), "| turnover a year now", round(turnover("AGG", n, "now"), 2), "steps", round(turnover("AGG", n, "8-12"), 2))
        g = s.Z[n]["growth"]["8-12"].loc[s.Z[n]["S"][0]:]; print("    growth dial between 0 and 1 in", f"{((g > 0) & (g < 1)).mean():.0%} of months")
    F = pd.read_csv(CACHE / "french_xtech.csv", index_col=0, parse_dates=True); rf = pd.read_csv(CACHE / "french_rf.csv", index_col=0, parse_dates=True).iloc[:, 0].reindex(F.index).fillna(0); q = (1 + F.market).cumprod()
    for lab, mult in (("1x", 1), ("2x", 2)):
        print(f"\nstock market switch, bills otherwise, {lab}; 1927-1956, 1957-1986")
        for k, v in {"10 months": (10,), "8-12 steps": range(8, 13), "8": (8,), "9": (9,), "11": (11,), "12": (12,)}.items():
            w = frac(q, v); w.index = [F.index[F.index <= d][-1] for d in w.index]; w = w[~w.index.duplicated()].reindex(F.index).ffill().shift(1).fillna(0); r = mult * F.market - (mult - 1) * (rf + .01 / 252); o = w * r + (1 - w) * rf - w.diff().abs().fillna(0) * 2 * COST; print(f"  {k:12s}" + "   ".join(txt(stats(o.loc[a:b])) for a, b in (("1927-08", "1956"), ("1957", "1986"))))
    z = s.Z[s.N[1]]; st = z["S"][-1]; g = float(z["growth"]["8-12"].iloc[-1]); px = E.load_all().SPY.dropna().resample("ME").last(); print("\nJanuary book if today were month end: growth dial", g, "SPY", round(px.iloc[-1], 2), "needs", {n: round(px.iloc[-n:-1].mean(), 2) for n in range(8, 13)})
