"""Entry 129 — moving-average sell triggers on 3x funds, with the swing trade for the down phase.
See PREREGISTRATION_129.md.

    python3 -m research.swing.study_ma_cross
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.swing.data import CACHE, fetch_ohlc, load  # noqa: E402
from research.swing.lib import perf, sma  # noqa: E402
from research.swing.study_crash_guard import old_world, run  # noqa: E402
from research.swing.study_deep_band import END, MAIN, world  # noqa: E402
from research.swing.study_dissect import SIDE  # noqa: E402
from research.swing.study_swing_soxl import money  # noqa: E402

PAIRS = [(1, 200), (10, 50), (20, 50), (20, 200), (50, 200)]
NAME = {"SPX": "3x S&P 500", "NDX": "3x Nasdaq-100", "SOX": "3x chips (SOXL)"}


def up_state(c, p):
    f = c if p[0] == 1 else sma(c, p[0]); s = sma(c, p[1])
    return (f >= s).where(s.notna())


def bond_returns():
    y = fetch_ohlc("^TNX", "1962-01-01")["close"] / 100
    y0 = y.shift(1); n = 20                                     # 10-year par bond, semi-annual, repriced at the new yield
    v = (1 + y / 2) ** -n
    return (y0 / 252 + (y0 / y) * (1 - v) + v - 1).fillna(0.0)


def combine(up, core, down):
    """up: state at each close; core / down: that day's returns of the two holdings. Position follows the previous close."""
    pos = up.shift(1).fillna(False).astype(bool); sw = up.fillna(False).astype(bool) != pos
    return core.where(pos, down) - sw * SIDE, int(sw.sum())


def swing_bills(w, slot=0.5):
    a, tr = run(w, slot=slot); inv = np.zeros(len(w["days"]))
    for i, j, s, z in tr:
        inv[i + 1:j + 1] += z
    return a + (1 - inv) * w["rf"]


def lev_ret(r, rf, L=3):
    return L * r - (L - 1) * (rf + 0.01 / 252) - (0.0095 / 252 if L > 1 else 0)


def main():
    raw = load(); bill = fetch_ohlc("^IRX", "1950-01-01"); spx = fetch_ohlc("^GSPC", "1927-12-01"); spx = spx[spx.index <= END]
    ndx = raw["^NDX"][raw["^NDX"].index <= END]; sox = pd.read_csv(CACHE / "ohlc_^SOX.csv", index_col=0, parse_dates=True); sox = sox[sox.index <= END]
    bonds = bond_returns(); ief = raw["IEF"]["close"].pct_change().dropna()
    j = pd.concat([bonds, ief], axis=1).dropna().loc[:END]; print(f"10-year Treasury model against IEF since 2002: {perf(j.iloc[:, 0])['CAGR']:+.1%} against {perf(j.iloc[:, 1])['CAGR']:+.1%} a year, daily correlation {j.corr().iloc[0, 1]:.2f}\n")
    etf = {"SPY": raw["SPY"], "QQQ": raw["QQQ"]}; ix = {"SPY": raw["^GSPC"], "QQQ": raw["^NDX"]}; smh = {k: raw["SMH"] for k in etf}
    W = {"SPX": {"main": world(raw, etf, etf, "2000-07-01", END), "1928-49": old_world(spx, bill, "1928-10-15", "1949-12-31"), "1950-86": old_world(spx, bill, "1950-01-01", "1986-12-31")},
         "NDX": {"1986-00": world(raw, ix, ix, "1986-10-01", "2000-06-30")},
         "SOX": {"main": world(raw, etf, smh, "2000-07-01", END), "1995-00": world(raw, ix, {k: sox for k in ix}, "1995-06-01", "2000-06-30")}}
    W["NDX"]["main"] = W["SPX"]["main"]
    sig = {"SPX": spx["close"], "NDX": ndx["close"], "SOX": sox["close"]}
    own = {"SPX": raw["SPY"]["close"], "NDX": raw["QQQ"]["close"], "SOX": raw["SMH"]["close"]}
    show = {}
    for m in ("SPX", "NDX", "SOX"):
        holds = [k for k in W[m] if k != "main"]; cols = [*MAIN, "2000-26", *holds]; R = {}

        def per(d):
            return {**{k: perf(d["main"].loc[x:y]) for k, (x, y) in MAIN.items()}, "2000-26": perf(d["main"]), **{h: perf(d[h]) for h in holds if h in d}}
        H, P, D = {}, {}, {}
        for k, w in W[m].items():
            idx = w["days"]; rf = pd.Series(w["rf"], index=idx); r = (own[m] if k == "main" else sig[m]).pct_change().reindex(idx).fillna(0.0)
            H[k] = lev_ret(r, rf); P[k] = swing_bills(w, 0.5 if k not in ("1928-49", "1950-86") else 1.0)
            D[k] = {"CASH": rf, "SWING": P[k], "BONDS": bonds.reindex(idx).fillna(0.0), "SHORT": -r + rf - 0.01 / 252}
        print(f"=== {NAME[m]}: CAGR / maximum drawdown ===\n{'':28s}" + "".join(f"{c:>15s}" for c in cols))
        out = lambda lab, q, t="": print(f"   {lab:25s}" + "".join(f"{q[c]['CAGR']:+8.1%}{q[c]['maxDD']:+6.0%} " if c in q else " " * 15 for c in cols) + t)
        ph, pp = per(H), per(P); out("buy and hold 3x", ph); out("swing plan", pp)
        for act in ("CASH", "SWING", "BONDS") + (("SHORT",) if m == "SOX" else ()):
            v1 = v2 = v3 = 0
            for p in PAIRS:
                a, n = {}, 0
                for k, w in W[m].items():
                    if act == "BONDS" and k == "1928-49":
                        continue
                    st = up_state(sig[m], p).reindex(w["days"]).ffill()
                    x, s = combine(st, H[k], D[k][act])
                    a[k] = x.loc["1962":] if act == "BONDS" and k == "1950-86" else x; n = s if k == "main" else n
                q = per(a); R[act, p] = q
                hq = {**ph, **({"1950-86": perf(H["1950-86"].loc["1962":])} if act == "BONDS" and m == "SPX" else {})}
                c1 = all(q[c]["CAGR"] > hq[c]["CAGR"] for c in ("2000-26", *holds) if c in q) and all(q[c]["maxDD"] > hq[c]["maxDD"] for c in (*MAIN, *holds) if c in q)
                c2 = all(q[c]["CAGR"] > pp[c]["CAGR"] for c in MAIN) and q["2000-26"]["maxDD"] >= -0.6 and all(q[c]["maxDD"] >= -0.6 for c in holds if c in q)
                c3 = act == "SWING" and all(q[c]["CAGR"] > R["CASH", p][c]["CAGR"] for c in MAIN)
                v1 += c1; v2 += c2; v3 += c3
                out(f"{act} {p[0]}/{p[1]}", q, f" {n / 26.4:4.1f} switches a year{'  avoids' if c1 else ''}{'  beats plan' if c2 else ''}")
            print(f"      {act}: avoids the downside {v1} of 5 pairs -> {'YES' if v1 >= 4 else 'no'}; beats the swing plan {v2} of 5 -> {'YES' if v2 >= 4 else 'no'}" + (f"; swing better than cash {v3} of 5 -> {'YES' if v3 >= 4 else 'no'}" if act == "SWING" else ""))
        L2 = {}
        idx = W[m]["main"]["days"]; rf = pd.Series(W[m]["main"]["rf"], index=idx); r = own[m].pct_change().reindex(idx).fillna(0.0)
        for p in PAIRS:
            L2[p] = perf(combine(up_state(sig[m], p).reindex(idx).ffill(), lev_ret(r, rf, 2), D["main"]["SWING"])[0])
        print("      2x in the uptrend, swing in the downtrend, 2000-26: " + ", ".join(f"{p[0]}/{p[1]} {q['CAGR']:+.1%}/{q['maxDD']:+.0%}" for p, q in L2.items()) + "\n")
        show[m] = D["main"]
    print("=== Real funds, June 2011 to November 2026, $1,000 plus $150 a month ===")
    for m, f in (("SPX", "UPRO"), ("NDX", "TQQQ"), ("SOX", "SOXL")):
        fr = CACHE / f"lev3_{f}.csv"
        if not fr.exists():
            fetch_ohlc(f, "2009-06-01").to_csv(fr)
        g = pd.read_csv(fr, index_col=0, parse_dates=True)["close"].pct_change(); idx = W[m]["main"]["days"]; idx = idx[idx >= "2011-06-01"]; g = g.reindex(idx).fillna(0.0)
        q = lambda lab, a: print(f"   {f:5s}{lab:22s} CAGR {perf(a)['CAGR']:+6.1%} maxDD {perf(a)['maxDD']:+5.0%}  ${money(a)[0]:>10,.0f}")
        q("buy and hold", g); q("swing plan (synthetic)", show[m]["SWING"].loc[idx])
        for p in PAIRS:
            for act in ("CASH", "SWING"):
                q(f"{p[0]}/{p[1]} {act}", combine(up_state(sig[m], p).reindex(idx), g, show[m][act].loc[idx])[0])
    print("\n=== State at the latest close ===")
    for m, s in (("SPX", "^GSPC"), ("NDX", "^NDX"), ("SOX", "^SOX")):
        c = fetch_ohlc(s, "2024-06-01")["close"]; print(f"   {NAME[m]:18s} {c.index[-1].date()} " + ", ".join(f"{p[0]}/{p[1]} {'UP' if up_state(c, p).iloc[-1] else 'DOWN'}" for p in PAIRS))


if __name__ == "__main__":
    main()
