"""Entry 136 — the Aggressive tier: more return, and the 200-day guard. See PREREGISTRATION_136.md.

    python3 -m research.agg_max

It was run on matrix v12 (commit 338a06c). v13 adopted S1, so S1 and S2 change nothing when this is run now.
"""
from __future__ import annotations

from research.sell_triggers import COST, E, P, books, run, stats
from research.swing.data import fetch_ohlc
from research.vagg_max import halves


def setup():
    c = fetch_ohlc("^GSPC", "1985-01-01")["close"]; m = c.rolling(200).mean(); inside = (c >= m).where(m.notna()).ffill(); era = {}
    for name, mod, px, irx in (("1987-2006", P, P.load_all(), "IRX"), ("2007-2026", E, E.load_all(), "^IRX")):
        rets, td, act, alt = books(mod, px); old = name == "1987-2006"
        if "CASH" not in rets:
            rets = rets.assign(BILLS=(px[irx] / 100 / 252).reindex(rets.index).ffill().fillna(0.0))
        n = {"N1": "NDX", "N2": "NDX2", "N3": "NDX3", "TLT": "VUSTX", "TMF": "VUSTX3"} if old else {"N1": "QQQ", "N2": "QLD", "N3": "TQQQ", "TLT": "TLT", "TMF": "TMF"}
        era[name] = {"rets": rets.loc[:td["AGG"].index[-1]], "act": act["AGG"], "alt": {k: alt[k]["AGG"] for k in alt}, "n": n, "in": inside, "td": td["AGG"]}
    return era


def change(lab, w, n, keys):
    w = dict(w)
    if lab == "G" and "G1" in keys: w = {n["N2"]: .5, n["N3"]: .5}
    if lab == "S" and n["TLT"] in w and ("S1" in keys or "S2" in keys):
        x = w.pop(n["TLT"]); k = 1.0 if "S1" in keys else .5; w[n["TMF"]] = x * k
        if k < 1: w[n["TLT"]] = x * (1 - k)
    if lab == "D" and "D1" in keys: w[n["N2"]] = w.pop(n["N1"])
    return w


def go(e, keys=(), lag=0, cost=COST):
    f = lambda d: {s: (l, change(l, w, e["n"], keys)) for s, (l, w) in d.items()}; g = "P" in keys
    return run(e["rets"], f(e["act"]), {k: f(v) for k, v in e["alt"].items()}, e["in"] if g else None, "DEF" if g else None, lag, cost)[0]


def main():
    era = setup(); base = {n: go(e) for n, e in era.items()}; b = {n: stats(r) for n, r in base.items()}; H = sum((halves(r) for r in base.values()), [])
    print("check, no costs: " + "; ".join(f"{n} {stats(go(e, cost=0))['CAGR']:+.2%} here, {E.headline(e['td'])['CAGR']:+.2%} engine" for n, e in era.items()))
    show = lambda lab, R: print(f"{lab:30s}" + "".join(f"{s['CAGR']:+7.1%} / {s['maxDD']:5.1%} / {s['Sortino']:4.2f}     " for s in map(stats, R.values())) + "  ".join(f"{x:+6.1%}" for x in sum((halves(r) for r in R.values()), [])), end="")
    print(f"{'':30s}{'1987-2006':29s}{'2007-2026':29s}CAGR by half"); show("AGG now", base); print(); gain = {}

    def judge(keys, lab, lag=0):
        R = {n: go(e, keys, lag) for n, e in era.items()}; s = {n: stats(r) for n, r in R.items()}
        ok = all(s[n]["CAGR"] > b[n]["CAGR"] and s[n]["maxDD"] >= b[n]["maxDD"] - .05 for n in era) and sum(x > y for x, y in zip(sum((halves(r) for r in R.values()), []), H)) >= 3
        show(lab, R); print("  passes" if ok else "  no"); gain[keys[0] if keys else ""] = min(s[n]["CAGR"] - b[n]["CAGR"] for n in era); return ok
    T = {"G1": "half TQQQ", "S1": "TMF for TLT", "S2": "half of TLT in TMF", "D1": "QLD for QQQ"}
    good = [k for k in T if judge((k,), f"{k} {T[k]}")]
    pick = [max((k for k in good if k[0] == c), key=gain.get) for c in "GSD" if any(k[0] == c for k in good)]
    judge(("P",), "P guard, at the close"); judge(("P",), "P guard, one session late", 1)
    if pick:
        judge(tuple(pick), "C1 " + "+".join(pick)); judge((*pick, "P"), "C2 with the guard"); judge((*pick, "P"), "C2 one session late", 1)
    print("\nyearly return, points: guard minus AGG now")
    for n, e in era.items():
        y = lambda r: (1 + r).groupby(r.index.year).prod() - 1; x, z = y(base[n]), y(go(e, ("P",)))
        print("   " + ", ".join(f"{k} {x[k] * 100:+.0f} to {z[k] * 100:+.0f}" for k in x.index if abs(z[k] - x[k]) >= .01))
    print("worst day now / guard: " + "; ".join(f"{base[n].min():+.0%} / {go(e, ('P',)).min():+.0%}" for n, e in era.items()))
    s = era["2007-2026"]["in"].astype(bool); f = s.index[s != s.shift(1)]; print("last line crossings: " + ", ".join(f"{d.date()} {'in' if s[d] else 'out'}" for d in f[-14:]))


if __name__ == "__main__":
    main()
