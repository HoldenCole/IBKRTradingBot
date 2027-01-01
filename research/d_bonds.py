"""Entry 142 — Deflation Treasuries only in an uptrend. See PREREGISTRATION_142.md.

    python3 -m research.d_bonds
"""
import numpy as np, pandas as pd
from research.mod_max import setup
from research.sell_triggers import COST, E, P, run, stats

TIERS = ("CONS", "MOD", "AGG", "VAGG")


def load():
    era = setup()
    for n, mod, bond, irx, long, lev, cash in (("1987-2006", P, "VUSTX", "IRX", "VUSTX", "VUSTX3", "CASH"), ("2007-2026", E, "TLT", "^IRX", "TLT", "TMF", "SHY")):
        px = mod.load_all(); m = px[bond].dropna().resample("ME").last(); b = px[irx].dropna().resample("ME").last(); ok = m.rolling(10).count() >= 10
        era[n].update(up=(m > m.rolling(10).mean()) | ~ok, hike=b > b.shift(12), long=long, lev=lev, cash=cash)
    return era


def change(e, st, lab, w, k):
    if lab != "D" or not k or bool(e["up"].asof(st)) or (k == "T3" and not bool(e["hike"].asof(st))): return w
    w = dict(w)
    for a in ((e["lev"],) if k == "T2" else (e["long"], e["lev"])):
        if a in w: w[e["cash"]] = w.get(e["cash"], 0) + w.pop(a)
    return w


def go(e, tier, k=""):
    f = lambda d: {s: (l, change(e, s, l, w, k)) for s, (l, w) in d.items()}; g = tier == "CONS"
    return run(e["rets"], f(e["act"][tier]), {q: f(v[tier]) for q, v in e["alt"].items()}, e["in"] if g else None, "DEF" if g else None, 0, COST)[0]


if __name__ == "__main__":
    era = load()
    for t in ("AGG", "CONS", "MOD", "VAGG"):
        print(t)
        for k, lab in (("", "now"), ("T1", "T1 both, uptrend only"), ("T2", "T2 only the 3x"), ("T3", "T3 downtrend and rates rising")):
            print(f"   {lab:32s}" + "   ".join("{CAGR:+.2%} / {maxDD:.1%} / {Sortino:.2f}".format(**stats(go(e, t, k))) for e in era.values()))
    print("\nAGG, Deflation months with bonds in a downtrend: month held, book now / T1 / T2, long bond, rates rising")
    for n, e in era.items():
        R = {k: go(e, "AGG", k) for k in ("", "T1", "T2", "T3")}; S = sorted(e["act"]["AGG"]); rows = []; allD = []
        for i, s in enumerate(S):
            if e["act"]["AGG"][s][0] != "D": continue
            hi = S[i + 1] if i + 1 < len(S) else R[""].index[-1]; c = lambda r: (1 + r[(r.index > s) & (r.index <= hi)]).prod() - 1
            if hi <= s: continue  # the coming month has no returns yet
            up = bool(e["up"].asof(s)); allD.append((up, c(R[""])))
            if not up: rows.append(((s + pd.offsets.MonthEnd(1)).strftime("%Y-%m"), c(R[""]), c(R["T1"]), c(R["T2"]), c(e["rets"][e["long"]].fillna(0)), bool(e["hike"].asof(s))))
        d = pd.DataFrame(rows, columns=["month", "now", "T1", "T2", "bond", "rising"])
        print(n, f"Deflation months {len(allD)}, uptrend {sum(u for u, _ in allD)} (mean {np.mean([x for u, x in allD if u]):+.2%}), downtrend {len(d)}")
        if len(d):
            print(d.assign(**{k: (d[k] * 100).round(1) for k in ("now", "T1", "T2", "bond")}).to_string(index=False))
            for lab, x in (("all", d), ("rates rising", d[d.rising]), ("rates not rising", d[~d.rising])):
                if len(x): print(f"   {lab:17s} n={len(x):2d} mean now {x.now.mean():+.2%} T1 {x['T1'].mean():+.2%} T2 {x['T2'].mean():+.2%} | T1 better in {int((x['T1'] > x.now).sum())} | worst now {x.now.min():+.1%} T1 {x['T1'].min():+.1%}")
    e = era["2007-2026"]; print("\nlatest: uptrend", bool(e["up"].iloc[-1]), "rates rising", bool(e["hike"].iloc[-1]))
