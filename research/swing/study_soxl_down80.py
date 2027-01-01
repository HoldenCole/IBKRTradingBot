"""Entry 166: buy a 3x chip fund 80% below its high, sell a third at the double (PREREGISTRATION_166.md).

    python3 -W ignore -m research.swing.study_soxl_down80 [file to save]
"""
import sys

import numpy as np, pandas as pd
from research.sell_triggers import P
from research.swing.data import fetch_ohlc
from src.portfolio.trend_cycle import fetch_close

COST = .0005; EXITS = {"X1": "thirds at 2x, 4x, 8x", "X2": "third at 2x, rest under the 200-day", "X3": "third at 2x, rest at the old high", "X4": "all at 2x", "X5": "no selling"}


def prices():
    x = fetch_ohlc("^SOX", "1994-05-01")["raw_close"].dropna(); f = P.load_all().FSELX.dropna(); real = fetch_close("SOXL", "10y"); old = pd.read_csv("research/cache/lev3_SOXL.csv", index_col=0, parse_dates=True).raw_close.dropna(); old = old / old.asof(real.index[0]) * real.iloc[0]; real = pd.concat([old[old.index < real.index[0]], real])
    r = pd.concat([f.loc[:x.index[0]].pct_change(), x.pct_change().iloc[1:]]).dropna(); r = r[~r.index.duplicated()]; b = (fetch_ohlc("^IRX", "1985-01-01")["raw_close"] / 100 / 252).reindex(r.index).ffill().bfill(); syn = 3 * r - 2 * (b + .01 / 252) - .0095 / 252; rr = real.pct_change().dropna(); both = syn.index.intersection(rr.index)
    print("check, 2010 to now: rebuilt", f"{(1 + syn[both]).prod():.1f}x", "real", f"{(1 + rr[both]).prod():.1f}x", "daily correlation", round(syn[both].corr(rr[both]), 4)); return pd.concat([syn[syn.index < rr.index[0]], rr]).clip(lower=-.99)


def trade(p, s, i, ex, high):
    """Value of $1 bought at close i, day by day, and the exit day (None if still open)."""
    b = p[i]; u = np.array([1 / 3] * 3); cash = -COST; v = np.empty(len(p) - i); v[0] = 1 - COST; above = False; left = [0, 1, 2]
    for j in range(i + 1, len(p)):
        m = p[j] / b; above |= p[j] > s[j]; sell = []
        if ex == "X4" and m >= 2: sell = left[:]
        elif ex != "X5" and ex != "X4":
            if 0 in left and m >= 2: sell.append(0)
            if ex == "X1": sell += [n for n, g in ((1, 4), (2, 8)) if n in left and m >= g]
            elif ex == "X2" and above and p[j] < s[j]: sell += [n for n in (1, 2) if n in left]
            elif ex == "X3" and p[j] >= high: sell += [n for n in (1, 2) if n in left]
        for n in sell: cash += m / 3 * (1 - COST); left.remove(n)
        v[j - i] = cash + len(left) * m / 3
        if not left or (ex == "X2" and left == [0]): 
            if left == [0]: cash += m / 3 * (1 - COST); left.remove(0); v[j - i] = cash
            v[j - i:] = v[j - i]; return v, j
    return v, None


def cases(p, s, dd, hi, cut, ex, start=0):
    out = []; i = max(start, 252)
    while i < len(p):
        if dd[i] <= -cut and dd[i - 1] > -cut:
            v, j = trade(p, s, i, ex, hi[i]); out.append((i, j, v)); 
            if j is None: break
            i = j
        i += 1
    return out


if __name__ == "__main__":
    r = prices(); q = (1 + r).cumprod(); d = q.index; p = q.values; s = q.rolling(200).mean().values; H = {n: q.rolling(w, min_periods=1).max().values for n, w in (("1y", 252), ("3y", 756))}; D = {n: p / h - 1 for n, h in H.items()}; Y10 = d.searchsorted(pd.Timestamp("2010-03-11")); print("prices", d[0].date(), "to", d[-1].date(), "| now", f"{D['1y'][-1]:.0%} below the one-year high")
    for n, cut in (("1y", .8), ("3y", .8)):
        print(f"\nbuy 80% below the {n} high")
        for ex in EXITS:
            c = cases(p, s, D[n], H[n], .8, ex); print(f" {ex} {EXITS[ex]}: {len(c)} cases, average {np.mean([v[-1] for *_, v in c]):.2f}x, middle {np.median([v[-1] for *_, v in c]):.2f}x, winners {np.mean([v[-1] > 1 for *_, v in c]):.0%}")
            for i, j, v in c:
                m = p[i:] / p[i]; dbl = np.argmax(m >= 2) if (m >= 2).any() else None; low = m[:dbl].min() if dbl else m.min(); print(f"    {d[i].date()} fell a further {low - 1:4.0%} before " + (f"doubling after {dbl / 21:.0f} months" if dbl else "now, never doubled") + f" | result {v[-1]:.2f}x " + (f"out {d[j].date()}" if j else "still open") + " | after 1, 3, 5 years " + " ".join(f"{v[k]:.2f}x" if k < len(v) else "-" for k in (252, 756, 1260)) + f" | low {v.min():.2f}x")
    print("\nother levels, main sells X2, one-year high:"); A = {}
    for cut in (.7, .75, .8, .85, .9): c = cases(p, s, D["1y"], H["1y"], cut, "X2"); A[cut] = np.mean([v[-1] for *_, v in c]); print(f"  {cut:.0%}: {len(c)} cases, average {A[cut]:.2f}x, middle {np.median([v[-1] for *_, v in c]):.2f}x, winners {np.mean([v[-1] > 1 for *_, v in c]):.0%}, results " + " ".join(f"{d[i].year}:{v[-1]:.2f}x" for i, _, v in c))
    done = lambda c: [x for x in c if d[x[0]] < pd.Timestamp("2026-06-01")]; main = done(cases(p, s, D["1y"], H["1y"], .8, "X2")); f = np.array([v[-1] for *_, v in main]); pre = [v[-1] for i, _, v in main if i < Y10]; post = [v[-1] for i, _, v in main if i >= Y10]
    rng = np.random.default_rng(166); last = d.searchsorted(pd.Timestamp("2026-06-01")); one = {}; val = lambda i: one.setdefault(i, trade(p, s, i, "X2", H["1y"][i])[0][-1]); pool = rng.integers(252, last, 600); [val(int(i)) for i in pool]; vals = np.array(list(one.values())); luck = np.array([rng.choice(vals, len(f)).mean() for _ in range(1000)])
    print(f"\nmain version without 2026: {len(f)} cases, average {f.mean():.2f}x, middle {np.median(f):.2f}x, winners {(f > 1).mean():.0%}; before 2010 {np.mean(pre):.2f}x (n={len(pre)}), after {np.mean(post) if post else float('nan'):.2f}x (n={len(post)}); random days average {vals.mean():.2f}x, middle {np.median(vals):.2f}x, beats {(luck < f.mean()).mean():.0%} of random sets")
    ok = [len(f) >= 5 and (f > 1).mean() > .5 and f.mean() >= 2, bool(pre and post) and np.mean(pre) > 1 and np.mean(post) > 1, (luck < f.mean()).mean() > .95, all(A[c] > 1 for c in A)]; print("bar 1-4:", ok, "PASS" if all(ok) else "no")
    if len(sys.argv) > 1: pd.to_pickle({"q": q, "dd": pd.Series(D["1y"], index=d)}, sys.argv[1])
