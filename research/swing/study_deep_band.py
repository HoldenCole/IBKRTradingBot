"""Entry 127 — the deep band break in SOXL and the 3x funds, at bigger size. See PREREGISTRATION_127.md.

    python3 -m research.swing.study_deep_band
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.swing.data import CACHE, fetch_ohlc, load  # noqa: E402
from research.swing.lib import bollinger, daily_features, perf  # noqa: E402
from research.swing.study_dissect import SIDE, entry_rule, exit_rule  # noqa: E402
from research.swing.study_swing_soxl import money  # noqa: E402

END = "2026-11-30"
MAIN = {"A 2000-06": ("2000-07-01", "2006-12-31"), "B 2007-16": ("2007-01-01", "2016-12-31"), "C 2017-26": ("2017-01-01", END)}
VAR = {"base": (False, False), "G": (True, False), "B": (False, True), "GB": (True, True)}
LAB = {"base": "baseline", "G": "ignore the gate when deep", "B": "all free cash when deep", "GB": "both"}


def world(raw, sig, hold, start, end, lev=3):
    """sig / hold: {slot name: price frame} for the signal index and what is bought."""
    raw = {k: v[v.index <= END] for k, v in raw.items()}
    f = daily_features(raw); f = f.loc[start:end]
    rf = (raw["^IRX"]["close"] / 100 / 252).reindex(f.index).ffill().fillna(0.0)
    gate = (f.quad.isin(["G", "R"]) & ~(f.spy_ext200.between(0, 0.03) & (f.rvol20 > 0.16))).values
    w = {"days": f.index, "gate": gate, "rf": rf.values, "lev": lev, "s": {}}
    for s in sig:
        d = sig[s].loc[:end]; e, r2 = entry_rule(d); _, _, lo, _, _ = bollinger(d["close"], 20, 2.0)
        w["s"][s] = {"e": e.reindex(f.index).fillna(False).values.astype(bool), "rsi": r2.reindex(f.index).values,
                     "gap": (d["close"] / lo - 1).reindex(f.index).values, "x": exit_rule(d).reindex(f.index).fillna(False).values.astype(bool),
                     "r": hold[s]["close"].reindex(f.index).pct_change().fillna(0.0).values}
    return w


def run(w, ungate=False, big=False, depth=0.01, max_hold=10, big_random=None, seed=0):
    """Daily account returns and the trades. big_random: that many signals, drawn at random, get the bigger size instead."""
    n, S, L = len(w["days"]), w["s"], w["lev"]
    fin = (L - 1) * (w["rf"] + 0.01 / 252) + (0.0095 / 252 if L > 1 else 0.0)
    a, held, tr = np.zeros(n), {}, []
    lucky = None
    if big_random is not None:
        k, total = big_random; lucky = set(np.random.default_rng(seed).choice(total, k, replace=False))
    for i in range(n):
        for s, h in list(held.items()):
            g = L * S[s]["r"][i] - fin[i]
            a[i] += h["w"] * g; h["g"] *= 1 + g
            if S[s]["x"][i] or i - h["i"] >= max_hold:
                a[i] -= h["w"] * SIDE
                tr.append({"entry": w["days"][h["i"]], "exit": w["days"][i], "sym": s, "w": h["w"], "deep": h["deep"], "gate": bool(w["gate"][h["i"]]), "ret": h["g"] - 1 - 2 * SIDE})
                del held[s]
        c = []
        for s in S:
            deep = bool(S[s]["gap"][i] <= -depth)
            if s not in held and not np.isnan(S[s]["rsi"][i]) and ((S[s]["e"][i] and w["gate"][i]) or (deep and (w["gate"][i] or ungate) and (ungate or big))):
                c.append((S[s]["rsi"][i], s, deep))
        for _, s, deep in sorted(c):
            free = 1 - sum(h["w"] for h in held.values())
            if free < 0.01:
                break
            up = (len(tr) + len(held)) in lucky if lucky is not None else big and deep
            size = free if up else min(0.5, free)
            held[s] = {"i": i, "w": size, "g": 1.0, "deep": deep}; a[i] -= size * SIDE
    return pd.Series(a, index=w["days"]), pd.DataFrame(tr)


def describe(lab, t):
    t = t[t.deep]
    if not len(t):
        return
    for g, x in (("gate open", t[t.gate]), ("gate shut", t[~t.gate])):
        if len(x):
            print(f"      {lab:12s} {g}: {len(x):3d} trades, mean {x.ret.mean():+6.1%}, won {(x.ret > 0).mean():.0%}, worst {x.ret.min():+.0%} ({x.loc[x.ret.idxmin(), 'entry'].date()})")


def main():
    raw = load()
    sox = pd.read_csv(CACHE / "ohlc_^SOX.csv", index_col=0, parse_dates=True)
    ix = {"SPY": raw["^GSPC"], "QQQ": raw["^NDX"]}; etf = {"SPY": raw["SPY"], "QQQ": raw["QQQ"]}
    W = {"S": {"main": world(raw, etf, {k: raw["SMH"] for k in etf}, "2000-07-01", END), "H 1995-00": world(raw, ix, {k: sox for k in ix}, "1995-06-01", "2000-06-30")},
         "L": {"main": world(raw, etf, etf, "2000-07-01", END), "X 1987-95": world(raw, ix, ix, "1987-01-01", "1995-05-31")}}
    good = []
    for side, name in (("S", "held in SOXL (3x SMH)"), ("L", "held in 3x SPY / 3x QQQ")):
        hk = [k for k in W[side] if k != "main"][0]; rows, T = {}, {}
        for v, (u, b) in VAR.items():
            a, t = run(W[side]["main"], u, b); h, th = run(W[side][hk], u, b); T[v] = (t, th)
            rows[v] = {**{p: perf(a.loc[x:y]) for p, (x, y) in MAIN.items()}, hk: perf(h), "all A-C": perf(a)}
        cols = [*MAIN, hk, "all A-C"]
        print(f"=== {name}: CAGR / maximum drawdown ===\n{'':32s}" + "".join(f"{c:>16s}" for c in cols) + "   trades")
        for v, r in rows.items():
            print(f"   {v:5s}{LAB[v]:24s}" + "".join(f"{r[c]['CAGR']:+9.1%}{r[c]['maxDD']:+7.0%}" for c in cols) + f"   {len(T[v][0])} + {len(T[v][1])}")
        b0 = rows["base"]; four = cols[:4]
        for v in ("G", "B", "GB"):
            r = rows[v]; lost = [c for c in four if r[c]["CAGR"] <= b0[c]["CAGR"]]
            ok = "no" if lost else "UPGRADE" if all(r[c]["maxDD"] >= b0[c]["maxDD"] for c in four) else "HIGHER-RETURN OPTION" if all(r[c]["maxDD"] >= -0.6 for c in four) else "no (a fall beyond -60%)"
            print(f"   {v}-{side}: {ok}" + (f", return not higher in {', '.join(lost)}" if lost else ""))
            if ok in ("UPGRADE", "HIGHER-RETURN OPTION"):
                good.append((side, v))
        print("   deep-break trades on their own (from the version that ignores the gate):")
        for p, (x, y) in MAIN.items():
            t = T["G"][0]; describe(p, t[(t.entry >= x) & (t.entry <= y)])
        describe(hk, T["G"][1]); print()
    print("=== Checks on anything that earned a verdict ===" if good else "=== Nothing earned a verdict, so checks 1 and 2 do not apply ===")
    for side, v in good:
        w = W[side]["main"]; u, b = VAR[v]; a, t = run(w, u, b); real = perf(a)["CAGR"]
        if b:
            k = int((t.w > 0.5).sum()); r = np.array([perf(run(w, u, False, big_random=(k, len(t)), seed=s)[0])["CAGR"] for s in range(200)])
            print(f"   {v}-{side} 1. bigger size on {k} random signals: median {np.median(r):+.1%}, 95th {np.percentile(r, 95):+.1%}; real {real:+.1%}: {'beats' if real > np.percentile(r, 95) else 'does not beat'} the 95th")
        base = {m: perf(run(w, max_hold=m)[0])["CAGR"] for m in (5, 10, 15)}
        g = {(d, m): perf(run(w, u, b, depth=d, max_hold=m)[0])["CAGR"] - base[m] for d in (0, .005, .01, .015, .02) for m in (5, 10, 15)}
        print(f"   {v}-{side} 2. neighbours above the baseline: {sum(x > 0 for x in g.values())} of 15: " + ", ".join(f"{d:.1%}/{m}d {x * 100:+.1f}" for (d, m), x in g.items()))
    print("\n=== Real funds, June 2011 to November 2026, $1,000 plus $150 a month ===")
    F = {}
    for s in ("SOXL", "UPRO", "TQQQ"):
        f = CACHE / f"lev3_{s}.csv"
        if not f.exists():
            fetch_ohlc(s, "2009-06-01").to_csv(f)
        F[s] = pd.read_csv(f, index_col=0, parse_dates=True)
    for name, hold in (("SOXL", {"SPY": F["SOXL"], "QQQ": F["SOXL"]}), ("UPRO/TQQQ", {"SPY": F["UPRO"], "QQQ": F["TQQQ"]})):
        w = world(raw, etf, hold, "2011-06-01", END, lev=1)
        for v, (u, b) in VAR.items():
            a, t = run(w, u, b); bal, paid = money(a)
            print(f"   {name:10s} {v:5s}{LAB[v]:26s} CAGR {perf(a)['CAGR']:+6.1%} maxDD {perf(a)['maxDD']:+5.0%}  ${bal:>9,.0f} from ${paid:,.0f}, {len(t)} trades")


if __name__ == "__main__":
    main()
