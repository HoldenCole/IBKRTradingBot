"""Do stocks that keep bottoming and jumping keep doing it? (idea from GoPro and Destination XL.) Descriptive; rules set before the first run.

    python3 -W ignore -m research.penny.bounces <price folder>

Low: a close followed by a rise of 30% or more. High: a close followed by a fall of 25% or more. Repeat bouncer: at least 3 rises of 40% or more, each
finished in the last 252 sessions. Bought at the next open, once per fall, when the close is 40% under the last high. Price then 25 cents to $3, $30,000 a
day or more (Destination XL trades about that). Sold at +40% (limit), at the close if 20% under the purchase price, or after 60 sessions. A stock that
stops trading is sold at its last close. Before the bid/ask spread.
"""
import glob, sys

import numpy as np, pandas as pd

from research.penny.watchlist import adjust

UP, DN, FALL, TGT, STOP, H = .30, .25, .40, .40, .20, 60


def entries(c):
    """(day, number of 40% rises finished in the last 252 sessions) for each fall of 40% from a high. Uses only closes up to that day."""
    out, done, d, lo, hi, fired = [], [], 0, c[0], c[0], False
    for i, p in enumerate(c):
        if d <= 0:
            lo = min(lo, p)
            if p >= lo * (1 + UP): d, start, hi, fired = 1, lo, p, False
        if d > 0:
            hi = max(hi, p)
            if p <= hi * (1 - DN):
                if hi / start - 1 >= .4: done.append(i)
                d, lo = -1, p
        if d < 0 and not fired and p <= hi * (1 - FALL): fired = True; out.append((i, sum(i - k <= 252 for k in done)))
    return out


def trade(O, Hi, C, i):
    e, n = O[i + 1], len(C)
    for j in range(i + 1, min(i + 1 + H, n)):
        if Hi[j] >= e * (1 + TGT): return max(O[j] / e - 1, TGT) if j > i + 1 else TGT, "target"
        if C[j] <= e * (1 - STOP): return C[j] / e - 1, "stop"
    return C[min(i + H, n - 1)] / e - 1, "time"


def run(files, spl):
    px = pd.concat([pd.read_pickle(f) for f in files]); px = px[(px.close > 0) & (px.open > 0) & (px.volume > 0)]; sub = px[px.close < 3].act_symbol.unique(); end = pd.to_datetime(px.date).max(); out = []
    for s, g in px[px.act_symbol.isin(sub)].groupby("act_symbol"):
        if len(g) < 260: continue
        real = g.sort_values("date").close.values; g = adjust(g, spl.get(s, [])); d = pd.to_datetime(g.date).values; med = g.dollar.rolling(20).median().values; O, Hi, C = (g[k].values for k in ("open", "high", "close"))
        for i, k in entries(C):
            if i < 252 or i + 1 >= len(C) or not .25 <= real[i] <= 3 or not med[i] >= 30_000 or (i + H >= len(C) and (end - pd.Timestamp(d[-1])).days < 7): continue
            r, why = trade(O, Hi, C, i)
            if r < 20: out.append((d[i], s, k, real[i], med[i], r, why))
    return pd.DataFrame(out, columns=["date", "sym", "rallies", "price", "dollar", "ret", "why"])


if __name__ == "__main__":
    o = sys.argv[1]; sp = pd.read_csv(f"{o}/split.csv", keep_default_na=False, na_values=[""]); spl = {k: list(zip(g.ex_date, g.to_factor, g.for_factor)) for k, g in sp.groupby("act_symbol")}
    T = run([f for f in sorted(glob.glob(o + "/p20*.pkl")) if "p2019" in f or "p2023" in f], spl); T.to_pickle(o + "/bounces.pkl")
    for a, b in (("2019", "2022"), ("2023", "2026")):
        for nm, f in {"repeat bouncers (3+ rises)": T.rallies >= 3, "1 or 2 rises": T.rallies.between(1, 2), "none": T.rallies == 0, "repeat bouncers under $1": (T.rallies >= 3) & (T.price < 1), "repeat bouncers $250k+ a day": (T.rallies >= 3) & (T.dollar >= 250_000)}.items():
            q = T[f & (T.date >= a) & (T.date <= b + "-12-31")]; print(f"{a}-{b} {nm:30s} {len(q):5d} trades {q.sym.nunique():4d} stocks | hit +40% {(q.why == 'target').mean():4.0%} | stopped {(q.why == 'stop').mean():4.0%} | average {q.ret.mean():+.1%} | typical {q.ret.median():+.1%}")
    print(T[T.sym.isin(["GPRO", "DXLG", "TYGO", "AKBA"])].sort_values(["sym", "date"]).round(3).to_string(index=False))
