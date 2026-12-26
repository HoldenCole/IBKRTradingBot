"""Entry 131 — daily sell triggers on the main portfolio, and getting back into the right book.
See PREREGISTRATION_131.md.

    python3 -m research.sell_triggers
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import research.engine as E  # noqa: E402
import research.engine_pre2007 as P  # noqa: E402
from research.swing.data import fetch_ohlc  # noqa: E402
from src.regime.quadrant import Quadrant  # noqa: E402

COST = 0.0005
TIERS = ("MOD", "AGG", "VAGG")
TRIG = {"U": "price > 50d > 200d (indices rule)", "P": "price vs 200d", "B5": "5% below 200d", "X1": "50d vs 200d", "X2": "20d vs 200d", "X3": "10d vs 50d"}
ACTS = {"CASH": "to bills", "DEF": "to the defensive book", "BOTH": "to bills, and back in early"}


def states(c: pd.Series) -> pd.DataFrame:
    """True = in. Known at that close."""
    c = c.dropna(); m = {n: c.rolling(n).mean() for n in (10, 20, 50, 200)}; ok = m[200].notna()
    b, s = np.ones(len(c), bool), True
    gap = (c / m[200] - 1).values
    for i, g in enumerate(gap):
        if g == g:
            s = False if g < -0.05 else True if g >= 0 else s
        b[i] = s
    d = pd.DataFrame({"U": (c > m[50]) & (m[50] > m[200]), "P": c >= m[200], "B5": b, "X1": m[50] >= m[200], "X2": m[20] >= m[200], "X3": m[10] >= m[50]})
    return d.where(ok).ffill()


def books(mod, px, **kw):
    """Each tier's actual monthly books, plus the books it would hold in G, R and S with the same side signals."""
    real_q = mod.quadrant_series

    def capture(force=None):
        rec = {}

        def tf(tier, st, lab, w):
            rec.setdefault(tier, {})[st] = (lab, dict(w)); return w
        mod.quadrant_series = (lambda *a, **k: real_q(*a, **k).map(lambda _: force)) if force is not None else real_q
        try:
            out = mod.build(px, transform=tf, **kw)
        finally:
            mod.quadrant_series = real_q
        return out, rec
    (rets, _, td, _), act = capture()
    alt = {k: capture(q)[1] for k, q in (("G", Quadrant.GROWTH), ("R", Quadrant.REFLATION), ("S", Quadrant.STAGFLATION))}
    return rets, td, act, alt


def run(rets, act, alt, trig=None, action=None, lag=0, cost=COST):
    """Daily returns of one tier. trig: True = in, at each close."""
    stamps = sorted(act); idx = rets.index; R = rets.fillna(0.0)
    bills = "CASH" if "CASH" in rets else "BILLS"
    st_in = None if trig is None else trig.shift(1 + lag).reindex(idx, method="ffill").fillna(True).astype(bool).values
    m_of = np.searchsorted(np.array(stamps, dtype="datetime64[ns]"), idx.values, side="left") - 1      # days after a month end use its book
    cols = {a: R[a].values for a in R}; out = np.full(len(idx), np.nan); prev, n = None, 0
    for i in range(len(idx)):
        if m_of[i] < 0:
            continue
        s = stamps[m_of[i]]; lab, w = act[s]
        if st_in is not None:
            if lab in "GR" and not st_in[i]:
                w = {bills: 1.0} if action in ("CASH", "BOTH") else alt["S"][s][1]
            elif lab in "SD" and st_in[i] and action == "BOTH":
                w = alt["R" if lab == "S" else "G"][s][1]
        r = sum(cols[a][i] * x for a, x in w.items())
        if prev is not None and w != prev:
            r -= cost * sum(abs(w.get(a, 0) - prev.get(a, 0)) for a in set(w) | set(prev)); n += 1
        out[i] = r; prev = w
    return pd.Series(out, index=idx).dropna(), n


def stats(r):
    y = len(r) / 252; q = (1 + r).cumprod(); c = float(q.iloc[-1] ** (1 / y) - 1); dn = r[r < 0].std() * np.sqrt(252)
    return {"CAGR": c, "Sortino": c / dn, "maxDD": float((q / q.cummax() - 1).min())}


def shrink(r, rf, target):
    if stats(r)["CAGR"] <= target:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(30):
        k = (lo + hi) / 2; lo, hi = (k, hi) if stats(r * k + (1 - k) * rf)["CAGR"] < target else (lo, k)
    return hi


def f(s):
    return f"{s['CAGR']:+6.1%} /{s['maxDD']:4.0%} /{s['Sortino']:5.2f}"


def main():
    pm = E.load_all(); po = P.load_all(); era = {}
    for name, mod, px, spy, irx, kw in (("1987-2006", P, po, "VFINX", "IRX", {}), ("2007-2026", E, pm, "SPY", "^IRX", {})):
        rets, td, act, alt = books(mod, px, **kw); rf = (px[irx] / 100 / 252).reindex(rets.index).ffill().fillna(0.0)
        if "CASH" not in rets:
            rets = rets.assign(BILLS=rf)
        end = td["AGG"].index[-1]; rets = rets.loc[:end]
        S = states((px[spy] if name != "1987-2006" else px["GSPC"]).dropna())
        era[name] = {"rets": rets, "act": act, "alt": {t: {k: alt[k][t] for k in alt} for t in TIERS}, "S": S, "rf": rf, "td": td}
    print("check against the engines, no costs: " + "; ".join(f"{n} AGG {stats(run(e['rets'], e['act']['AGG'], e['alt']['AGG'], cost=0)[0])['CAGR']:+.1%} here, {E.headline(e['td']['AGG'])['CAGR']:+.1%} engine" for n, e in era.items()))
    base = {(n, t): run(e["rets"], e["act"][t], e["alt"][t])[0] for n, e in era.items() for t in TIERS}

    def judge(tr, ac, t, lag=0):
        cut = better = True; txt = []
        for n, e in era.items():
            b = base[n, t]; r, k = run(e["rets"], e["act"][t], e["alt"][t], e["S"][tr], ac, lag); s, sb = stats(r), stats(b)
            z = shrink(b, e["rf"].reindex(b.index), s["CAGR"]); c = stats(b * z + (1 - z) * e["rf"].reindex(b.index))
            cut &= s["maxDD"] >= sb["maxDD"] + 0.05 and s["maxDD"] > c["maxDD"] and sb["CAGR"] - s["CAGR"] <= 0.02
            better &= s["CAGR"] > sb["CAGR"]; txt.append(f"{f(s)}  {k / len(r) * 252:4.1f}/yr  control {c['maxDD']:4.0%}")
        return cut, cut and better, txt
    good = []
    for t in ("AGG", "VAGG", "MOD"):
        print(f"\n=== {t}: CAGR / maximum drawdown / Sortino, switches a year, and the drawdown of the model shrunk to the same CAGR ===\n{'':44s}{'1987-2006':50s}2007-2026")
        print(f"   {'the model':41s}" + "".join(f"{f(stats(base[n, t])):50s}" for n in era))
        for tr in TRIG:
            for ac in ACTS:
                cut, better, txt = judge(tr, ac, t)
                print(f"   {tr:3s}{TRIG[tr][:24] if ac == 'CASH' else '':25s}{ac:13s}" + "".join(f"{x:50s}" for x in txt) + ("BETTER OUTRIGHT" if better else "CUTS THE DOWNSIDE" if cut else "no"))
                if t == "AGG" and cut:
                    good.append((tr, ac))
    print("\n=== Checks on AGG verdicts ===" if good else "\n=== No trial earned a verdict on AGG ===")
    for tr, ac in good:
        a, b = judge(tr, ac, "AGG", 1), judge(tr, ac, "VAGG")
        print(f"   {tr} {ac}: one session later {'holds' if a[0] else 'fails'} ({' | '.join(a[2])}); VAGG {'holds' if b[0] else 'fails'} -> {'STANDS' if a[0] and b[0] else 'lead only'}")

    print("\n=== The same triggers on the plain S&P 500, in or in bills ===")
    g = fetch_ohlc("^GSPC", "1927-12-01")["close"]; bill = fetch_ohlc("^IRX", "1950-01-01")["close"] / 100 / 252
    r = g.pct_change().fillna(0.0); rf = bill.reindex(g.index).ffill().fillna(0.02 / 252); S = states(g)
    spans = (("1928", "1949"), ("1950", "1986"), ("1987", "2006"), ("2007", "2026")); print(" " * 40 + "".join(f"{a + '-' + b:>18s}" for a, b in spans))
    row = lambda lab, x: print(f"   {lab:37s}" + "".join(f"   {stats(x.loc[a:b])['CAGR']:+6.1%} /{stats(x.loc[a:b])['maxDD']:4.0%} " for a, b in spans))
    row("held throughout", r)
    for k in TRIG:
        p = S[k].shift(1).fillna(True).astype(bool); row(f"{k} {TRIG[k]}", r.where(p, rf) - (p != p.shift(1).fillna(True)) * COST)

    print("\n=== The indices rule by itself on the Nasdaq-100 fund, against AGG ===")
    for n, base_sym in (("1987-2006", "NDX"), ("2007-2026", "QQQ")):
        e = era[n]; px = po if n == "1987-2006" else pm; c = px[base_sym].dropna(); q = c.pct_change().reindex(e["rets"].index).fillna(0.0); rf = e["rf"]; i = base[n, "AGG"].index
        p = states(c)["U"].shift(1).reindex(q.index).ffill().fillna(False).astype(bool); sw = (p != p.shift(1).fillna(False)) * COST
        print(f"   {n}: held 1x {f(stats(q.loc[i]))}; " + "; ".join(f"rule {L}x {f(stats(((L * q - (L - 1) * (rf + .01 / 252) - (.0095 / 252 if L > 1 else 0)).where(p, rf) - sw).loc[i]))}" for L in (1, 2, 3)) + f"; AGG {f(stats(base[n, 'AGG']))}")

    print("\n=== AGG's worst falls, and the same dates with each trigger (CASH) ===")
    for n, e in era.items():
        b = base[n, "AGG"]; T = {k: run(e["rets"], e["act"]["AGG"], e["alt"]["AGG"], e["S"][k], "CASH")[0] for k in TRIG}
        for d in E.drawdown_episodes(b, 5):
            w = slice(b.index[b.index.get_loc(d["peak"])], d["trough"]); pr = lambda x: (1 + x.loc[w]).prod() - 1
            print(f"   {d['peak'].date()} to {d['trough'].date()}: model {pr(b):+.0%}; " + ", ".join(f"{k} {pr(T[k]):+.0%}" for k in TRIG))
    print("\nstate at the last close: " + ", ".join(f"{k} {'IN' if era['2007-2026']['S'][k].iloc[-1] else 'OUT'}" for k in TRIG) + f" ({era['2007-2026']['S'].index[-1].date()})")


if __name__ == "__main__":
    main()
