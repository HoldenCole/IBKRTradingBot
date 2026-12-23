"""Entry 163: do the quadrant balances shift the odds of the scenarios, a year and a month ahead? (PREREGISTRATION_163.md)

    python3 -m research.scenario_odds [file to save]
"""
import sys

import numpy as np, pandas as pd
from research.swing.data import fetch_ohlc
from src.data.yahoo import fetch_yahoo_daily
from src.portfolio.trend_cycle import cycle, quadrants, trend

ERAS = (("1930", "1949"), ("1950", "1986"), ("1987", "2006"), ("2007", "2026")); SY = ("steady rise", "rise, 10% fall", "nowhere", "bear"); SM = ("up 2%+", "flat", "down 2%+")
YEAR, MONTH = ("Y1", "Y2", "Y3", "Y4", "200"), ("M1", "M2", "M3", "M4", "200"); PULL = {252: 12, 21: 24}
NAME = {"Y1": "monthly cycle quadrant", "Y2": "monthly trend quadrant", "Y3": "monthly readings above zero (2, 1, 0)", "Y4": "cycle and trend quadrant", "M1": "weekly cycle quadrant", "M2": "weekly trend quadrant", "M3": "weekly stage", "M4": "monthly readings above zero (2, 1, 0)", "200": "control: above or below the 200-day"}


def closes():
    c = fetch_ohlc("^GSPC", "1927-12-30")["raw_close"].dropna(); x = fetch_yahoo_daily("^GSPC", "1mo"); return pd.concat([c, x[~x.index.isin(c.index)]]).sort_index()


def table(c):
    v = c.values; sma = c.rolling(200).mean().values; per = c.index.to_period("M"); last = np.r_[np.flatnonzero(per[1:] != per[:-1]), len(c) - 1]; mc = c.iloc[last]; a, b = quadrants(cycle(mc)).values, quadrants(trend(mc)).values
    wk = c.index.to_period("W-FRI"); wend = np.r_[np.flatnonzero(wk[1:] != wk[:-1]), len(c) - 1]; rows = []
    for j, i in enumerate(last):
        if np.isnan(a[j]) or np.isnan(b[j]): continue
        w = pd.Series(np.r_[v[wend[wend < i][-80:]], v[i]]); q1, q2 = quadrants(cycle(w)).values, quadrants(trend(w)).values
        n = [next((z for z in range(1, len(q)) if q[-z - 1] != q[-1]), len(q)) if q[-1] == 4 else 0 for q in (q1, q2)]; stage = "none" if max(n) == 0 else "early" if max(n) <= 3 else "mature"
        r = dict(date=c.index[i], Y1=int(a[j]), Y2=int(b[j]), Y3=int(a[j] in (2, 3)) + int(b[j] in (2, 3)), M1=int(q1[-1]), M2=int(q2[-1]), M3=stage, y=-1, m=-1, dip=np.nan, fall20=np.nan, **{"200": "above" if v[i] >= sma[i] else "below"}); r["Y4"] = f"{r['Y1']}{r['Y2']}"; r["M4"] = r["Y3"]
        if i + 252 < len(v): p = v[i:i + 253] / v[i]; e = p[-1] - 1; f = (p / np.maximum.accumulate(p) - 1).min(); r["y"] = (0 if f > -.1 else 1) if e >= .1 else 2 if e > -.1 and f > -.2 else 3; r["yret"] = e; r["fall20"] = float(f <= -.2)
        if i + 21 < len(v): p = v[i:i + 22] / v[i]; e = p[-1] - 1; r["m"] = 0 if e >= .02 else 2 if e <= -.02 else 1; r["mret"] = e; r["dip"] = float(p.min() <= .95)
        rows.append(r)
    return pd.DataFrame(rows)


def skill(x, y, era, h, k):
    """Brier skill in each period with odds from the other three. x: reading as integer codes, y: scenario, era: 0..3, h: horizon."""
    out = []; nx = x.max() + 1; gap = 12 if h == 252 else 1; pos = np.arange(len(x))
    for e in range(4):
        te = era == e; lo, hi = pos[te][0], pos[te][-1]; tr = ~te & ~((pos >= lo - gap) & (pos < lo)) & ~((pos > hi) & (pos <= hi + gap)); N = np.zeros((nx, k)); np.add.at(N, (x[tr], y[tr]), 1); base = N.sum(0) / N.sum(); O = (N + PULL[h] * base) / (N.sum(1, keepdims=True) + PULL[h]); Y = np.eye(k)[y[te]]
        out.append(1 - ((O[x[te]] - Y) ** 2).sum() / ((base - Y) ** 2).sum())
    return np.array(out)


if __name__ == "__main__":
    c = closes(); D = table(c); now = D.iloc[-1]; print("now:", now.to_dict()); D = D[D.date >= "1930"]; rng = np.random.default_rng(163)
    for h, col, S, R in ((252, "y", SY, YEAR), (21, "m", SM, MONTH)):
        d = D[D[col] >= 0].reset_index(drop=True); y = d[col].values; era = np.array([next(i for i, (a, b) in enumerate(ERAS) if int(a) <= t.year <= int(b)) for t in d.date]); k = len(S); sh = rng.integers(24, len(d) - 24, 1000); res = {}
        print(f"\n=== next {h} sessions, {len(d)} month ends, base rate {dict(zip(S, np.round(np.bincount(y, minlength=k) / len(y), 2)))}\nout-of-sample skill by period, average, rank against 1,000 random shifts")
        for r in R: x = pd.factorize(d[r])[0]; s = skill(x, y, era, h, k); z = np.array([skill(np.roll(x, q), y, era, h, k).mean() for q in sh]); res[r] = (s, (z < s.mean()).mean())
        for r in R: s, p = res[r]; ok = s[2] > 0 and s[3] > 0 and max(s[:2]) > 0 and p > .95 and s.mean() > res["200"][0].mean(); print(f"  {r:4s}{NAME[r]:40s}" + " ".join(f"{a:+.1%}" for a in s) + f"  avg {s.mean():+.2%}  beats {p:.0%} of shifts" + ("" if r == "200" else "  PASS" if ok else "  no"))
        extra = "fall20" if h == 252 else "dip"; ret = "yret" if h == 252 else "mret"
        for r in R:
            print(f"  {NAME[r]}: odds by reading (all years; n months, separate spells), chance of {'a 20% fall' if h == 252 else 'being 5% under'}, middle return, then share up in the four periods")
            for v in sorted(d[r].unique(), key=str): g = d[d[r] == v]; sp = int((np.diff(g.index) > 1).sum() + 1); print(f"    {'> ' if v == now[r] else '  '}{v!s:7s} n={len(g):4d} ({sp:3d})  " + "  ".join(f"{a} {np.mean(g[col] == i):.0%}" for i, a in enumerate(S)) + f" | {g[extra].mean():.0%} | {g[ret].median():+.1%} | " + " ".join(f"{(q[ret] > 0).mean():.0%} (n={len(q)})" if len(q := g[era[g.index] == i]) else "-" for i in range(4)))
    both = D[(D.Y1 == now.Y1) & (D.Y2 == now.Y2) & (D.y >= 0)]; print("\nexact monthly pair as now:", {S: round((both.y == i).mean(), 2) for i, S in enumerate(SY)}, "n", len(both)); e = both[(both.M2 == now.M2)]; print("and the weekly trend as now:", {S: round((e.y == i).mean(), 2) for i, S in enumerate(SY)}, "n", len(e), [str(t)[:7] for t in e.date])
    if len(sys.argv) > 1: D.to_pickle(sys.argv[1])
    for h, col, ret, x in ((252, "y", "yret", "fall20"), (21, "m", "mret", "dip")): d = D[D[col] >= 0]; print(f"\nall months, next {h}: middle {d[ret].median():+.1%}, up {(d[ret] > 0).mean():.0%}, {x} {d[x].mean():.0%}")
    for lab, g in (("both monthly readings at 3, now", D[D.Y4 == "33"]), ("monthly cycle at 4, trend at 3", D[D.Y4 == "43"]), ("both monthly at 4", D[D.Y4 == "44"]), ("both monthly at 2", D[D.Y4 == "22"]), ("both at 3 and under the 200-day", D[(D.Y4 == "33") & (D["200"] == "below")]), ("both at 3 and above the 200-day", D[(D.Y4 == "33") & (D["200"] == "above")])): q = g[g.y >= 0]; print(f"{lab:34s} n={len(q):3d} spells {int((np.diff(q.index) > 1).sum() + 1):3d}", " ".join(f"{a} {(q.y == i).mean():.0%}" for i, a in enumerate(SY)), f"20% fall {q.fall20.mean():.0%} middle {q.yret.median():+.1%} up {(q.yret > 0).mean():.0%}; since 1987 n={len(r := q[q.date >= '1987'])}", " ".join(f"{(r.y == i).mean():.0%}" for i in range(4)), f"20% fall {r.fall20.mean():.0%}")
    # the frozen table the month-end message reads
    import json
    def cell(g, col, ret, x, k): return {"n": int(len(g)), "odds": [round(float((g[col] == i).mean()), 4) for i in range(k)], "fall": round(float(g[x].mean()), 4), "middle": round(float(g[ret].median()), 4)}
    y, m = D[D.y >= 0], D[D.m >= 0]; a, b = ("y", "yret", "fall20", 4), ("m", "mret", "dip", 3); by = lambda d, c, z: {str(v): cell(g, *z) for v, g in d.groupby(c)}
    json.dump({"source": "TESTS.md entry 163, month ends 1930 to 2026", "year": {"all": cell(y, *a), "pair": by(y, "Y4", a), "above_zero": by(y, "Y3", a)}, "month": {"all": cell(m, *b), "cycle": by(m, "M1", b), "trend": by(m, "M2", b)}}, open("src/portfolio/scenario_odds.json", "w"), indent=1)
