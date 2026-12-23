"""Entry 134 — maximise the Very Aggressive tier's return. See PREREGISTRATION_134.md.

    python3 -m research.vagg_max

It was run on matrix v10 (commit 2c40b0f). v11 adopted S1, so S1 changes nothing when this is run now.
"""
from __future__ import annotations

from research.sell_triggers import COST, E, P, books, np, pd, run, stats

EQ = {"TQQQ", "QLD", "NDX3", "NDX2"}
HALVES = (("1987", "1996"), ("1997", "2006"), ("2007", "2016"), ("2017", "2026"))


def setup():
    from research.engine import price
    era = {}
    for name, mod, px, spy, irx in (("1987-2006", P, P.load_all(), "GSPC", "IRX"), ("2007-2026", E, E.load_all(), "SPY", "^IRX")):
        rets, td, act, alt = books(mod, px); old = name == "1987-2006"; rf = (px[irx] / 100 / 252).reindex(rets.index).ffill().fillna(0.0)
        lev = lambda b, n: n * rets[b] - (n - 1) * (rf + .01 / 252) - .0095 / 252
        rets = rets.assign(SOXL=lev("FSELX" if old else "SMH", 3), UGL=lev("CEF" if old else "GLD", 2))
        if "CASH" not in rets:
            rets = rets.assign(BILLS=rf)
        n = {"T3": "NDX3" if old else "TQQQ", "EN": "FSENX2" if old else "ERX", "AU": "CEF" if old else "GLD", "TLT": "VUSTX" if old else "TLT", "TMF": "VUSTX3" if old else "TMF"}
        c = px[spy].dropna(); m = c.rolling(200).mean()
        era[name] = {"rets": rets.loc[:td["VAGG"].index[-1]], "act": act["VAGG"], "alt": {k: alt[k]["VAGG"] for k in alt}, "n": n, "in": (c >= m).where(m.notna()).ffill(), "td": td["VAGG"], "rf": rf}
    return era


def change(lab, w, n, keys):
    w = dict(w); eq = next((a for a in w if a in EQ), None)
    if lab == "G" and "G1" in keys: w = {n["T3"]: .5, "SOXL": .5}
    if lab == "G" and "G2" in keys: w = {"SOXL": 1.0}
    if lab == "R" and "R1" in keys: w = {a: (.5 if a == eq else x * .5 / (1 - w[eq])) for a, x in w.items()}
    if lab == "R" and "R2" in keys: w = {("UGL" if a == n["AU"] else a): x for a, x in w.items()}
    if lab == "R" and "R3" in keys: w = {n["T3"]: .5, n["EN"]: .5}
    if lab == "R" and "R4" in keys: w = {n["T3"]: 1.0}
    if lab == "S" and "S1" in keys: w = {(n["TMF"] if a == n["TLT"] else a): x for a, x in w.items()}
    if lab == "D" and ("D1" in keys or "D2" in keys):
        x = w.pop(eq); add = min(.15, w[n["TMF"]]) if "D2" in keys else 0; w[n["T3"]] = x + add; w[n["TMF"]] -= add
    return w


def go(e, keys=(), lag=0, cost=COST, rets=None):
    f = lambda d: {s: (l, change(l, w, e["n"], keys)) for s, (l, w) in d.items()}
    g = "P" in keys
    return run(e["rets"] if rets is None else rets, f(e["act"]), {k: f(v) for k, v in e["alt"].items()}, e["in"] if g else None, "DEF" if g else None, lag, cost)[0]


def halves(r):
    return [stats(r.loc[a:b])["CAGR"] for a, b in HALVES if len(r.loc[a:b]) > 500]


def main():
    era = setup(); base = {n: go(e) for n, e in era.items()}; H = sum((halves(base[n]) for n in era), [])
    print("check, no costs: " + "; ".join(f"{n} {stats(go(e, cost=0))['CAGR']:+.2%} here, {E.headline(e['td'])['CAGR']:+.2%} engine" for n, e in era.items()))
    print(f"\n{'':28s}{'1987-2006: CAGR / fall / Sortino':36s}{'2007-2026':32s}CAGR by half: " + ", ".join(a + "-" + b[2:] for a, b in HALVES))
    show = lambda lab, R: print(f"{lab:28s}" + "".join(f"{s['CAGR']:+7.1%} / {s['maxDD']:5.1%} / {s['Sortino']:4.2f}       " for s in (stats(r) for r in R.values())) + "  ".join(f"{x:+6.1%}" for x in sum((halves(r) for r in R.values()), [])), end="")
    show("VAGG now", base); print(); gain = {}

    def judge(keys, lab):
        R = {n: go(e, keys) for n, e in era.items()}; d = [stats(R[n])["CAGR"] - stats(base[n])["CAGR"] for n in era]
        ok = min(d) > 0 and sum(a > b for a, b in zip(sum((halves(r) for r in R.values()), []), H)) >= 3 and all(stats(r)["maxDD"] >= -.75 for r in R.values())
        show(lab, R); late = ""
        if "P" in keys:
            L = {n: stats(go(e, keys, 1)) for n, e in era.items()}; b = all(L[n]["CAGR"] > stats(base[n])["CAGR"] for n in era); ok &= b
            late = "  one session late " + " | ".join(f"{s['CAGR']:+.1%} / {s['maxDD']:.0%}" for s in L.values())
        print(f"  {'RAISES' if ok else 'no'}{late}"); gain[lab.split()[0]] = min(d)
        return ok
    T = {"G1": "half SOXL", "G2": "all SOXL", "R1": "50% TQQQ", "R2": "2x gold", "R3": "TQQQ / ERX", "R4": "all TQQQ", "S1": "TMF for TLT", "D1": "TQQQ for QLD", "D2": "more TQQQ", "P": "200-day guard"}
    good = [k for k in T if judge((k,), f"{k} {T[k]}")]
    pick = [max((k for k in good if k[0] == c), key=gain.get) for c in "GRSD" if any(k[0] == c for k in good)]
    nosemi = [k for k in pick if k[0] != "G"]; combos = {"C1x": nosemi, "C2x": nosemi + ["P"]} | ({"C1": pick, "C2": pick + ["P"]} if pick != nosemi else {})
    print("\ncombinations (x = without semiconductors)")
    for lab, k in combos.items():
        judge(tuple(k), f"{lab} {'+'.join(k)}")
    print("\npassing:", good)


if __name__ == "__main__":
    main()
