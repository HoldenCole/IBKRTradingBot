"""Entry 128 — crash insurance on triggers, and getting out before major crashes. See PREREGISTRATION_128.md.

    python3 -m research.swing.study_crash_guard
"""
from __future__ import annotations

import sys
from math import sqrt
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.swing.data import CACHE, fetch_ohlc, load  # noqa: E402
from research.swing.lib import perf, sma  # noqa: E402
from research.swing.study_deep_band import END, MAIN, world  # noqa: E402
from research.swing.study_dissect import SIDE, entry_rule, exit_rule  # noqa: E402

PAR = {"T1": -0.04, "T2": -0.05, "T3": 0.30, "T4": -3.0, "T5": 200}
NEAR = {"T1": (-0.03, -0.05), "T2": (-0.04, -0.07), "T3": (0.25, 0.40), "T4": (-2.5, -3.5), "T5": (150, 250)}
LAB = {"T1": "down 4% in two days", "T2": "5% loss stop", "T3": "5-day volatility 30%+", "T4": "5-day fall of 3 sigma", "T5": "below 200-day average"}


def triggers(c, par=PAR):
    lr = np.log(c).diff(); s60 = lr.rolling(60).std().shift(5)
    return pd.DataFrame({"T1": c / c.shift(2) - 1 <= par["T1"], "T3": lr.rolling(5).std() * sqrt(252) >= par["T3"],
                         "T4": np.log(c / c.shift(5)) / (s60 * sqrt(5)) <= par["T4"], "T5": c < sma(c, par["T5"])})


def old_world(spx, bill, start, end):
    """S&P 500 alone, no regime gate, for 1928-1986."""
    e, r2 = entry_rule(spx); d = spx.loc[start:end].index
    rf = (bill["close"] / 100 / 252).reindex(d).ffill().fillna(0.02 / 252).values
    return {"days": d, "gate": np.ones(len(d), bool), "rf": rf, "lev": 3, "s": {"SPY": {"e": e.reindex(d).values.astype(bool), "rsi": r2.reindex(d).values,
            "x": exit_rule(spx).reindex(d).values.astype(bool), "r": spx["close"].pct_change().reindex(d).fillna(0.0).values}}}


def run(w, trig=None, action=None, stop=None, slot=0.5, max_hold=10):
    """trig: daily True/False on w's days (or None); stop: loss stop on the trade's own index (or None)."""
    n, S, L = len(w["days"]), w["s"], w["lev"]
    fin = (L - 1) * (w["rf"] + 0.01 / 252) + (0.0095 / 252 if L > 1 else 0.0)
    on = np.zeros(n, bool) if trig is None else trig.reindex(w["days"]).fillna(False).values.astype(bool)
    a, held, tr, ban = np.zeros(n), {}, [], set()
    for i in range(n):
        for s, h in list(held.items()):
            a[i] += h["w"] * h["m"] * (L * S[s]["r"][i] - fin[i]); h["ix"] *= 1 + S[s].get("sig", S[s]["r"])[i]
            hit = on[i] or (stop is not None and h["ix"] - 1 <= stop)
            out = S[s]["x"][i] or i - h["i"] >= max_hold
            if out or (hit and action == "OUT"):
                a[i] -= h["w"] * h["m"] * SIDE; tr.append((h["i"], i, s, h["w"])); del held[s]
                if hit and stop is not None and not out:
                    ban.add(s)
            elif hit and action == "CUT" and h["m"] == 1:
                a[i] -= h["w"] * 2 / 3 * SIDE; h["m"] = 1 / 3
        ban = {s for s in ban if not S[s]["x"][i]}
        if not w["gate"][i] or (on[i] and action == "OUT"):
            continue
        for s in sorted((s for s in S if s not in held and s not in ban and S[s]["e"][i] and not np.isnan(S[s]["rsi"][i])), key=lambda s: S[s]["rsi"][i]):
            free = 1 - sum(h["w"] for h in held.values())
            if free < 0.01:
                break
            m = 1 / 3 if on[i] and action == "CUT" else 1.0; z = min(slot, free)
            held[s] = {"i": i, "w": z, "m": m, "ix": 1.0}; a[i] -= z * m * SIDE
    return pd.Series(a, index=w["days"]), tr


def worst5(a):
    return float(((1 + a).rolling(5).apply(np.prod, raw=True) - 1).min())


def scale_to(a, target):
    """Fraction of the plain plan that gives the target CAGR (1 when the target is not lower)."""
    if perf(a)["CAGR"] <= target:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(40):
        k = (lo + hi) / 2; lo, hi = (k, hi) if perf(a * k)["CAGR"] < target else (lo, k)
    return hi


class Puts:
    def __init__(self, days, min_dte=14):
        q = pd.read_parquet(CACHE / "options_eod" / "SPY_puts50.parquet")
        q = q[(q.ask >= q.bid) & (q.bid >= 0) & (q.ask > 0) & (q.ask <= 3 * q.bid + 0.10)]
        self.q = {d: g for d, g in q.groupby("date")}; self.min = min_dte

    def buy(self, d, S, otm):
        g = self.q.get(d)
        if g is None:
            return None
        g = g[(g.dte >= self.min) & ((g.strike / S - (1 - otm)).abs() <= 0.02)]
        if not len(g):
            return None
        g = g[g.dte == g.dte.min()]; r = g.iloc[np.abs(g.strike.values - (1 - otm) * S).argmin()]
        return r.expiration, r.strike, float(r.ask)

    def value(self, d, exp, k, S):
        g = self.q.get(d)
        if g is not None:
            x = g[(g.expiration == exp) & (g.strike == k)]
            if len(x):
                return float(x.bid.iloc[0]), float((x.bid.iloc[0] + x.ask.iloc[0]) / 2)
        return max(k - S, 0.0), max(k - S, 0.0)


def insure(w, tr, P, px, otm, on=None):
    """Daily put profit as a share of the account, and each put's cost as a share of the cover."""
    add = np.zeros(len(w["days"])); log = []; missing = 0
    for i, j, s, z in tr:
        st = i if on is None else next((k for k in range(i, j) if on[k]), None)
        if st is None:
            continue
        d = w["days"][st]; b = P.buy(d, px[d], otm)
        if b is None:
            missing += 1; continue
        exp, k, ask = b; u = 3 * z / px[d]; prev = ask
        for t in range(st + 1, j + 1):
            bid, mid = P.value(w["days"][t], exp, k, px[w["days"][t]]); v = bid if t == j else mid
            add[t] += u * (v - prev); prev = v
        add[st] -= u * 0.0065; add[j] -= u * 0.0065
        log.append({"d": d, "cost": ask / px[d], "ask": ask, "pl": (prev - ask) / px[d]})
    return pd.Series(add, index=w["days"]), pd.DataFrame(log), missing


def census(spx):
    c = spx["close"]; r = c.pct_change(); t = triggers(c); nx = r.shift(-1); n5 = c.shift(-5) / c - 1
    print("=== Every S&P 500 one-day fall of 6%+ since 1928: was the trigger on at the close BEFORE? ===")
    bad = nx <= -0.06; valid = c.rolling(200).count() == 200
    print(f"   {bad[valid].sum()} such days; {(bad & valid).loc['1950':].sum()} since 1950: " + ", ".join(str(spx.index[spx.index.get_loc(d) + 1].date()) for d in c.index[bad & valid & (c.index >= '1950')]))
    for k in t:
        x = t[k] & valid
        for lab, m in (("since 1928", c.index >= "1928"), ("since 1950", c.index >= "1950")):
            y = x & m; b = bad & valid & m
            print(f"   {k} {LAB[k]:24s} {lab}: on before {(y & bad).sum():2d} of {b.sum():2d}; on {y.sum() / (valid & m).sum():5.1%} of days; right {(y & bad).sum() / max(y.sum(), 1):.1%} of the time; next day {nx[y].mean():+.2%}, next 5 {n5[y].mean():+.2%} (all days {n5[valid & m].mean():+.2%})")
    print()


def main():
    raw = load(); bill = fetch_ohlc("^IRX", "1950-01-01")
    spx = fetch_ohlc("^GSPC", "1927-12-01"); spx = spx[spx.index <= END]
    census(spx)
    etf = {"SPY": raw["SPY"], "QQQ": raw["QQQ"]}; ix = {"SPY": raw["^GSPC"], "QQQ": raw["^NDX"]}
    W = {"main": world(raw, etf, etf, "2000-07-01", END), "X": world(raw, ix, ix, "1987-01-01", "1995-05-31"),
         "H1": old_world(spx, bill, "1928-10-15", "1949-12-31"), "H2": old_world(spx, bill, "1950-01-01", "1986-12-31")}
    sox = world(raw, etf, {k: raw["SMH"] for k in etf}, "2000-07-01", END)
    for s in etf:
        sox["s"][s]["sig"] = W["main"]["s"][s]["r"]
    slot = {"main": 0.5, "X": 0.5, "H1": 1.0, "H2": 1.0}
    base = {k: run(w, slot=slot[k])[0] for k, w in W.items()}; bs = run(sox)[0]

    def trial(t, act, par=PAR):
        f = None if t == "T2" else triggers(spx["close"], par)[t]; st = par["T2"] if t == "T2" else None
        r = {k: run(w, f, act, st, slot[k])[0] for k, w in W.items()}
        cost = perf(base["main"])["CAGR"] - perf(r["main"])["CAGR"]; k = scale_to(base["main"], perf(r["main"])["CAGR"])
        ok = all(worst5(r[h]) > worst5(base[h] * k) and perf(r[h])["maxDD"] > perf(base[h] * k)["maxDD"] for h in ("H1", "H2")) and cost <= 0.02
        return r, cost, k, ok, run(sox, f, act, st)[0]

    def line(lab, r, tail=""):
        print(f"   {lab:34s}" + "".join(f"{perf(r[h])['CAGR']:+7.1%}{perf(r[h])['maxDD']:+6.0%}{worst5(r[h]):+6.0%} |" for h in ("main", "H1", "H2", "X")) + tail)
    print("=== Getting out: CAGR, maximum drawdown, worst 5 sessions ===\n" + " " * 37 + "2000-2026 (live)    | 1928-49             | 1950-86             | 1987-95")
    line("the plan", base); works = []
    for t in PAR:
        for act in ("OUT", "CUT"):
            r, cost, k, ok, rs = trial(t, act)
            line(f"{t} {LAB[t]} {act}", r, f"  cost {cost * 100:+.1f} pts: {'WORKS' if ok else 'no'}")
            line(f"     plan at {k:.0%} size (control)", {h: base[h] * k for h in base})
            print("        by period A/B/C: " + ", ".join(f"{perf(r['main'].loc[x:y])['CAGR']:+.1%} (plan {perf(base['main'].loc[x:y])['CAGR']:+.1%})" for x, y in MAIN.values())
                  + f"; in SOXL {perf(rs)['CAGR']:+.1%} / {perf(rs)['maxDD']:+.0%} (plan {perf(bs)['CAGR']:+.1%} / {perf(bs)['maxDD']:+.0%})")
            if ok:
                works.append((t, act))
    for t, act in works:
        n = [trial(t, act, {**PAR, t: v})[3] for v in NEAR[t]]
        print(f"   neighbours of {t} {act}: {dict(zip(NEAR[t], n))} -> {'HOLDS' if all(n) else 'lead only'}")

    print("\n=== Insurance: SPY puts at real bid and ask, 2008 to 12 December 2025, full cover ===")
    end = "2025-12-12"; m = {k: v for k, v in W["main"].items()}
    a, tr = run(m); d = m["days"]; i0, i1 = d.searchsorted(pd.Timestamp("2008-01-02")), d.searchsorted(pd.Timestamp(end))
    tr = [x for x in tr if x[0] >= i0 and x[1] <= i1]; px = raw["SPY"]["raw_close"]
    b = a.iloc[i0:i1 + 1]; T = triggers(spx["close"]).reindex(d).fillna(False).any(axis=1).values
    x87, t87 = run(W["X"]); sp = raw["^GSPC"]["close"]; nd = raw["^NDX"]["close"]; oct19 = pd.Timestamp("1987-10-19"); dx = W["X"]["days"]
    open87 = [(dx[i], s, z) for i, j, s, z in t87 if dx[i] < oct19 < dx[j]]
    print(f"   the plan 2008-2025: CAGR {perf(b)['CAGR']:+.1%}, maxDD {perf(b)['maxDD']:+.0%}, worst 5 sessions {worst5(b):+.0%}, {len(tr)} trades; 19 October 1987 {x87[oct19]:+.0%}")
    good = []

    def put_trial(P, otm, rule):
        add, log, miss = insure(m, tr, P, px, otm, None if rule == "ALWAYS" else T)
        r = (a + add).iloc[i0:i1 + 1]; cost = perf(b)["CAGR"] - perf(r)["CAGR"]; k = scale_to(b, perf(r)["CAGR"])
        pay = 0.0
        for d0, s, z in open87:                                   # S&P puts, struck off the S&P close at entry
            dd = d0 if rule == "ALWAYS" else next((q for q in dx[(dx >= d0) & (dx < oct19)] if triggers(sp).loc[q].any()), None)
            if dd is not None:
                K = (1 - otm) * sp[dd]; pay += 3 * z * max(K - sp[oct19], 0) / sp[dd] - 3 * z * log.cost.mean() * (dd == dx[dx < oct19][-1])
        e87 = x87[oct19] + pay
        ok = worst5(r) >= worst5(b * k) and e87 > x87[oct19] * k and cost <= 0.02
        return r, log, miss, cost, k, e87, ok
    P = Puts(d)
    for otm in (0.05, 0.10, 0.15):
        for rule in ("ALWAYS", "TRIGGER"):
            r, log, miss, cost, k, e87, ok = put_trial(P, otm, rule)
            print(f"   {otm:.0%} below, {rule:7s} CAGR {perf(r)['CAGR']:+6.1%} maxDD {perf(r)['maxDD']:+4.0%} worst 5 {worst5(r):+4.0%} 1987 day est. {e87:+4.0%} | plan at {k:4.0%} size: maxDD {perf(b * k)['maxDD']:+4.0%} worst 5 {worst5(b * k):+4.0%} 1987 {x87[oct19] * k:+4.0%} | cost {cost * 100:+.1f} pts: {'WORKS' if ok else 'no'}")
            print(f"        {len(log)} puts ({miss} without a quote), average price {log.cost.mean():.2%} of the cover, got back {1 + log.pl.sum() / log.cost.sum():.0%}; one contract cost ${log.ask.median() * 100:,.0f} (median), ${log[log.d >= '2023'].ask.median() * 100:,.0f} since 2023")
            if ok:
                good.append((otm, rule))
    for otm, rule in good:
        n = {q: put_trial(Puts(d, q), otm, rule)[6] for q in (7, 21)}
        print(f"   neighbours of {otm:.0%} {rule}: {n} -> {'HOLDS' if all(n.values()) else 'lead only'}")


if __name__ == "__main__":
    main()
