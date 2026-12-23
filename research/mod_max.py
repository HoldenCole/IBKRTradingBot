"""Entry 139 — the Moderate tier. See PREREGISTRATION_139.md.

    python3 -m research.mod_max

It was run on matrix v15 (commit c523fa6). v16 adopted S1, so S1 changes nothing when this is run now.
"""
from __future__ import annotations

from research.sell_triggers import COST, E, P, books, pd, run, stats
from research.swing.data import fetch_ohlc
from research.vagg_max import halves


def setup():
    c = fetch_ohlc("^GSPC", "1985-01-01")["close"]; m = c.rolling(200).mean(); inside = (c >= m).where(m.notna()).ffill(); era = {}
    for name, mod, px, irx in (("1987-2006", P, P.load_all(), "IRX"), ("2007-2026", E, E.load_all(), "^IRX")):
        rets, td, act, alt = books(mod, px); old = name == "1987-2006"
        if "CASH" not in rets:
            rets = rets.assign(BILLS=(px[irx] / 100 / 252).reindex(rets.index).ffill().fillna(0.0))
        n = {"Q": "NDX", "SPY": "VFINX", "IEF": "VUSTX", "TLT": "VUSTX", "TMF": "VUSTX3", "GLD": "CEF" if "CEF" in rets else "FKRCX"} if old else {"Q": "QQQ", "SPY": "SPY", "IEF": "IEF", "TLT": "TLT", "TMF": "TMF", "GLD": "GLD"}
        era[name] = {"rets": rets.loc[:td["MOD"].index[-1]], "act": act, "alt": alt, "n": n, "in": inside, "td": td}
    return era


def change(lab, w, n, keys):
    w = dict(w)
    if lab == "G" and "G1" in keys: w = {n["Q"]: .85, n["IEF"]: .15}
    if lab == "G" and "G2" in keys: w = {n["Q"]: 1.0}
    if lab == "G" and "G3" in keys: w = {n["Q"]: .7, n["IEF"]: .15, n["GLD"]: .15}
    if (lab == "R" and "R1" in keys) or (lab == "D" and "D1" in keys): w[n["Q"]] = w.pop(n["SPY"])
    if lab == "S" and "S1" in keys and n["TLT"] in w and n["TMF"] not in w: w[n["TLT"]] /= 2; w[n["TMF"]] = w[n["TLT"]]
    return w


def go(e, keys=(), lag=0, cost=COST, tier="MOD"):
    f = lambda d: {s: (l, change(l, w, e["n"], keys) if tier == "MOD" else w) for s, (l, w) in d.items()}; g = "P" in keys
    return run(e["rets"], f(e["act"][tier]), {k: f(v[tier]) for k, v in e["alt"].items()}, e["in"] if g else None, "DEF" if g else None, lag, cost)[0]


def verdict(R, B):
    s, b = {n: stats(r) for n, r in R.items()}, {n: stats(r) for n, r in B.items()}; h, h0 = (sum((halves(r) for r in x.values()), []) for x in (R, B))
    dc = {n: s[n]["CAGR"] - b[n]["CAGR"] for n in B}; dd = {n: s[n]["maxDD"] - b[n]["maxDD"] for n in B}
    more = min(dc.values()) > 0 and sum(x > y for x, y in zip(h, h0)) >= 3 and min(dd.values()) >= -.02
    safe = dd["1987-2006"] >= .03 and dd["2007-2026"] >= 0 and min(dc.values()) >= -.005
    return more, safe, min(dc.values()), h


def main():
    era = setup(); base = {n: go(e) for n, e in era.items()}; ok, gain = [], {}
    print("check, no costs: " + "; ".join(f"{n} {stats(go(e, cost=0))['CAGR']:+.2%} here, {E.headline(e['td']['MOD'])['CAGR']:+.2%} engine; gold = {e['n']['GLD']}" for n, e in era.items()))
    print(f"{'':32s}{'1987-2006':27s}{'2007-2026':27s}{'2026':>6s}   CAGR by half")

    def show(lab, R, key=None):
        m, s, g, h = verdict(R, base); st = [stats(r) for r in R.values()]; y = (1 + R["2007-2026"].loc["2026"]).prod() - 1
        print(f"{lab:32s}" + "".join(f"{x['CAGR']:+6.1%} / {x['maxDD']:6.1%} / {x['Sortino']:4.2f}   " for x in st) + f"{y:+6.0%}   " + " ".join(f"{x:+6.1%}" for x in h) + ("" if lab == "MOD now" else "   MORE RETURN" if m else "   SMALLER FALLS" if s else "   no"))
        if key and (m or s): ok.append(key); gain[key] = g
    show("MOD now", base)
    for k, lab in {"G1": "QQQ 85, IEF 15", "G2": "QQQ 100", "G3": "QQQ 70, IEF 15, GLD 15", "R1": "QQQ for SPY", "S1": "half the TLT in TMF", "D1": "QQQ for SPY"}.items():
        show(f"{k} {lab}", {n: go(e, (k,)) for n, e in era.items()}, k)
    show("P guard, at the close", {n: go(e, ("P",)) for n, e in era.items()}); show("P guard, one session late", {n: go(e, ("P",), 1) for n, e in era.items()})
    show("B half AGG, half CONS", {n: .5 * go(e, tier="AGG") + .5 * go(e, ("P",), tier="CONS") for n, e in era.items()})
    pick = [max((k for k in ok if k[0] == c), key=gain.get) for c in "GRSD" if any(k[0] == c for k in ok)]
    if pick:
        show("C1 " + "+".join(pick), {n: go(e, tuple(pick)) for n, e in era.items()}); show("C2 with the guard", {n: go(e, (*pick, "P")) for n, e in era.items()}); show("C2 one session late", {n: go(e, (*pick, "P"), 1) for n, e in era.items()})
    sets = {"now": (), **({"C1": tuple(pick), "C2": (*pick, "P")} if pick else {}), "P": ("P",)}
    print("\nyears"); [print(pd.DataFrame({k: ((1 + r).groupby(r.index.year).prod() - 1) * 100 for k, r in ((k, go(e, v)) for k, v in sets.items())}).round(0).astype(int).T.to_string()) for e in era.values()]
    for n, r in base.items():
        q = (1 + r).cumprod(); u = q / q.cummax() - 1; t = u.idxmin(); print(f"worst fall {n}: {q.loc[:t].idxmax().date()} to {t.date()}")


if __name__ == "__main__":
    main()
