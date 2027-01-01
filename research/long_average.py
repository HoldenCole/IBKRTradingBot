"""How often the S&P 500 falls to its 200-week and 200-month averages, and what followed (descriptive, no rule tested).

    python3 -W ignore -m research.long_average [file to save]
"""
import sys

import numpy as np, pandas as pd
from research.scenario_odds import closes
from src.portfolio.trend_cycle import fetch_close


def lines(c):
    """200-week and 200-month averages known on each day: completed weeks or months plus the current close."""
    out = {}
    for n, f in (("week", "W-FRI"), ("month", "M")):
        p = c.index.to_period(f); last = c.groupby(p).last(); s = last.rolling(199).sum().shift(1); out[n] = pd.Series((p.map(s).astype(float).values + c.values) / 200, index=c.index)
    return pd.DataFrame(out)


def touches(c, a, apart=252):
    """First close at or under the average after a year or more above it."""
    b = (c <= a) & a.notna(); r, last = [], -10 ** 9
    for i in np.flatnonzero(b.values):
        if i - last > apart: r.append(i)
        last = i
    return r


def report(c, a, lab, dates=True):
    v, i0 = c.values, a.first_valid_index(); print(f"\n{lab}: now {c.iloc[-1]:,.0f}, average {a.iloc[-1]:,.0f}, a fall of {a.iloc[-1] / c.iloc[-1] - 1:.0%}; data from {i0.date()}")
    for i in touches(c, a):
        if c.index[i] < i0 + pd.Timedelta(days=400): continue
        w = v[max(0, i - 2520):i + 1]; pk = i - (len(w) - 1 - int(np.argmax(w))) if v[i] < w.max() else i; back = np.flatnonzero(v[i:] >= v[pk]); end = i + (back[0] if len(back) else len(v) - 1 - i); lo = i + int(np.argmin(v[i:end + 1])); f = lambda n: f"{v[i + n] / v[i] - 1:+.0%}" if i + n < len(v) else "-"
        print(f"  high {c.index[pk].date()}, touched {c.index[i].date()} after {(i - pk) / 21:.0f} months at {v[i] / v[pk] - 1:.0%}; lowest {v[lo] / v[i] - 1:.0%} further on {c.index[lo].date()} (total {v[lo] / v[pk] - 1:.0%}), low against the line {v[lo] / a.iloc[lo] - 1:+.0%}; after 1, 3, 5 years {f(252)} {f(756)} {f(1260)}")


def bears(c, L):
    """Falls of 20% or more from a high: did they reach each line?"""
    v = c.values; k = 0; i = 0; out = []
    while i < len(v):
        if v[i] >= v[k]: k = i
        elif v[i] / v[k] <= .8:
            j = i; lo = i
            while j < len(v) and v[j] < v[lo] * 1.2 and v[j] < v[k]:
                lo = j if v[j] < v[lo] else lo; j += 1
            s = slice(k, lo + 1); out.append((c.index[k].date(), c.index[lo].date(), v[lo] / v[k] - 1, *[bool((c.iloc[s] <= L[n].iloc[s]).any()) if L[n].iloc[k:lo + 1].notna().all() else None for n in L])); k = i = lo
            top = lo
            while i < len(v) and v[i] < v[lo] * 1.2: i += 1
            k = i if i < len(v) else k
        i += 1
    return pd.DataFrame(out, columns=["high", "low", "fall", *L.columns])


if __name__ == "__main__":
    c = closes(); L = lines(c)
    for n in L: report(c, L[n], f"S&P 500, 200-{n} average")
    b = bears(c, L); print("\nfalls of 20% or more\n" + b.assign(fall=b.fall.map("{:.0%}".format)).to_string(index=False))
    g = c / L.week - 1; now = g.iloc[-1]; near = g[(g > now - .05) & (g < now + .05)]; hit = lambda n: np.mean([(c.values[i:i + n] <= L.week.values[i:i + n]).any() for i in c.index.get_indexer(near.index) if i + n < len(c)]); base = lambda n: np.mean([(c.values[i:i + n] <= L.week.values[i:i + n]).any() for i in range(c.index.get_loc(L.week.first_valid_index()), len(c) - n, 5) if g.iloc[i] > 0])
    print(f"\nnow {now:.0%} over the 200-week average, higher than {(g.dropna() < now).mean():.0%} of days; days like it: {len(near)}, touched within 1 year {hit(252):.0%}, 2 years {hit(504):.0%}, 3 years {hit(756):.0%}; any day above the line {base(252):.0%}, {base(504):.0%}, {base(756):.0%}")
    x = pd.Series(L.month.values, L.index).dropna(); gm = (c / x - 1).dropna(); print(f"now {gm.iloc[-1]:.0%} over the 200-month average; at the highs of 2000 {gm.loc['2000'].max():.0%}, 2007 {gm.loc['2007'].max():.0%}, highest ever {gm.max():.0%} on {gm.idxmax().date()}; {(gm < gm.iloc[-1]).mean():.0%} of days were lower")
    from research.swing.data import fetch_ohlc
    z = fetch_ohlc("^NDX", "1985-10-01")["raw_close"].dropna(); Z = lines(z); report(z, Z.week, "Nasdaq-100, 200-week average"); report(z, Z.month, "Nasdaq-100, 200-month average")
    k = c.loc["2002-07":"2003-03"].idxmin(); print(f"\nlow of 2002 ({k.date()}) against the lines: {c[k] / L.week[k] - 1:+.0%} week, {c[k] / L.month[k] - 1:+.0%} month")
    w = c.groupby(c.index.to_period("W-FRI")).last().values; fl = lambda n: np.r_[w, np.full(n, w[-1])][-200:].mean(); print(f"200-week line if the price stays flat: {fl(26):,.0f} in half a year ({fl(26) / c.iloc[-1] - 1:.0%} from today's price), {fl(52):,.0f} in a year ({fl(52) / c.iloc[-1] - 1:.0%}); high of the year {c.iloc[-252:].max():,.0f}, line {L.week.iloc[-1] / c.iloc[-252:].max() - 1:.0%} from it")
    if len(sys.argv) > 1: pd.to_pickle({"c": c, "L": L}, sys.argv[1])
