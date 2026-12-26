"""Entry 154, part 2 — older strategies bought and sold in steps. See PREREGISTRATION_154.md.

    python3 -m research.swing.study_steps
"""
import numpy as np, pandas as pd
from research.swing.data import CACHE, fetch_ohlc
from research.swing.lib import bollinger, rsi, sma


def stats(r, y=252):
    q = (1 + r).cumprod(); c = q.iloc[-1] ** (y / len(r)) - 1; return {"CAGR": c, "maxDD": (q / q.cummax() - 1).min(), "Sortino": c / (r[r < 0].std() * y ** .5)}


def ok(s, b): a, d = s["CAGR"] - b["CAGR"], s["maxDD"] - b["maxDD"]; return ((a > 0 and d >= -.01) or (d >= .03 and a >= -.005)) and s["Sortino"] > b["Sortino"]


txt = lambda s: f"{s['CAGR']:+6.1%} / {s['maxDD']:4.0%} / {s['Sortino']:5.2f}"


def swing_pos(c, kind):
    """Share of one slot held after each close."""
    r, lo = rsi(c, 2), bollinger(c, 20, 2.0)[2]; sig = ((r < 10) & ((c < lo) | (c > sma(c, 200)))).values; x5, x10 = (c > sma(c, 5)).values, (c > sma(c, 10)).values; r, v = r.values, c.values; p, out, held, last = 0.0, np.zeros(len(c)), 0, 0.0
    size = lambda q: {"S1a": .5, "S1b": 1.0 if q < 2.5 else .75 if q < 5 else .5}.get(kind, 1.0)
    for i in range(len(v)):
        if p > 0:
            held += 1
            if held >= 10 or (x5[i] if kind != "S1c" else x10[i]): p = 0.0
            elif kind == "S1c" and x5[i]: p = min(p, .5)
            elif kind == "S1a" and v[i] < last: p = 1.0
            elif kind == "S1b" and sig[i]: p = max(p, size(r[i]))
        elif sig[i]: p, held, last = size(r[i]), 0, v[i]
        out[i] = p
    return pd.Series(out, index=c.index)


def lev(r, rf, k): return k * r - (k - 1) * (rf + .01 / 252) - .0095 / 252
def held(p, r, cash, side): w = p.shift(1).fillna(0); return w * r + (1 - w) * cash - w.diff().abs().fillna(0) * side


def show(title, X, eras, y=252):
    print("\n" + title); base = next(iter(X)); 
    for k, (r, w) in X.items():
        s = [stats(r.loc[a:b], y) for a, b in eras]; q = [stats(X[base][0].loc[a:b], y) for a, b in eras]; m = "" if k == base else "".join("Y" if ok(u, v) else "-" for u, v in zip(s, q)); print(f"  {k:40s}" + "   ".join(txt(u) for u in s) + f"   held {w.mean():.0%}   {m}{'  PASS' if m and '-' not in m else ''}")


if __name__ == "__main__":
    bill = fetch_ohlc("^IRX", "1984-01-01")["raw_close"] / 100 / 252; S = {}
    for t in ("SPY", "QQQ"):
        c = fetch_ohlc(t, "1998-06-01")["close"].dropna(); rf = bill.reindex(c.index).ffill().fillna(0); S[t] = (c, lev(c.pct_change().fillna(0), rf, 3), rf)
    E = (("1999-06", "2006-12"), ("2007-01", "2016-12"), ("2017-01", "2026-12")); X = {}
    for k, lab in (("S1", "S1 all in, all out"), ("S1a", "S1a half, then half on a lower close"), ("S1b", "S1b more when more oversold"), ("S1c", "S1c sell in halves")):
        ps = {t: swing_pos(S[t][0], k) for t in S}; X[lab] = (sum(.5 * held(ps[t], S[t][1], S[t][2], .0009) for t in S), sum(ps.values()) / 2)
    show("S1 swing plan at 3x, no regime gate", X, E); b, w = X["S1 all in, all out"]
    for lab in list(X)[1:]:
        q = X[lab][1].mean() / w.mean(); rf = S["SPY"][2].reindex(b.index); c = q * b + (1 - q) * rf; print(f"     all or nothing at the size of {lab[:3]} ({q:.0%}): " + "   ".join(txt(stats(c.loc[x:y])) for x, y in E))
    H = (("1987-01", "2006-12"), ("2007-01", "2026-12"))
    for lab, t in (("3x Nasdaq-100", "^NDX"), ("3x chips (FSELX as the index)", "FSELX")):
        c = fetch_ohlc(t, "1985-06-01")["close"].dropna(); rf = bill.reindex(c.index).ffill().fillna(0); r = lev(c.pct_change().fillna(0), rf, 3); one = {n: (c > sma(c, n)).astype(float) for n in (50, 100, 150, 200, 250)}
        X = {"200-day, all or nothing": one[200], "five averages in steps": sum(one.values()) / 5, **{f"  single {n}-day": one[n] for n in (50, 100, 150, 250)}}; show("S2 " + lab, {k: (held(p, r, rf, .0009), p) for k, p in X.items()}, H)
    c = fetch_ohlc("BTC-USD", "2014-09-01")["close"].dropna(); m = c.resample("ME").last(); on = {n: (m > m.rolling(n).mean()).astype(float).where(m.rolling(n).mean().notna()) for n in (6, 8, 10, 12, 14)}; d = lambda s: s.reindex(c.index.union(s.index)).ffill().reindex(c.index); r = c.pct_change().fillna(0); X = {"10-month, all or nothing": on[10], "five averages in steps": sum(on.values()) / 5, **{f"  single {n}-month": on[n] for n in (6, 8, 12, 14)}}
    # the running month's row sits at its calendar end, so no reading is used before that month has closed
    show("S3 bitcoin", {k: ((lambda q: held(q, r, 0.0, .0025))(d(p).loc["2015-11-01":].fillna(0)), d(p).loc["2015-11-01":]) for k, p in X.items()}, (("2015-11", "2021-05"), ("2021-06", "2026-12")), 365)
    print("\nnow: Nasdaq-100 above", {n: bool(v.iloc[-1]) for n, v in {k: (lambda z: z > sma(z, k))(fetch_ohlc("^NDX", "2024-01-01")["close"].dropna()) for k in (50, 100, 150, 200, 250)}.items()})
