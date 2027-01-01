"""Setup for 2027 against past years, and twelve-month ranges of the four portfolios. Descriptive (user request, 2026-12-23).

    python3 -m research.plan_2027 <weights file from research.after_tax_days> <file to save>
"""
import sys

import numpy as np, pandas as pd
from research import timing as t
from research.after_tax_days import KS, N, T
from research.swing.data import fetch_ohlc
from src.data.yahoo import fetch_yahoo_daily

A = 252


def fall(p): return (p / p.cummax() - 1).min()


def setups():
    c = fetch_ohlc("^GSPC", "1927-12-30")["raw_close"].dropna(); live = fetch_yahoo_daily("^GSPC", "1mo"); c = pd.concat([c, live[~live.index.isin(c.index)]]).sort_index()
    q = fetch_ohlc("^IXIC", "1971-02-05")["raw_close"].dropna(); bill = pd.read_csv("research/cache/fred_TB3MS.csv", index_col=0, parse_dates=True).iloc[:, 0]; rows = {}
    for y in range(1928, 2027):
        x = c.loc[:str(y)]; m = x.iloc[-200:].mean(); n = c.loc[str(y + 1)] if y < 2026 else None; z = q.loc[:str(y)]; b = bill.loc[:str(y)]
        rows[y + 1] = dict(gap=x.iloc[-1] / m - 1, below_high=x.iloc[-1] / x.iloc[-A:].max() - 1, year=x.iloc[-1] / c.loc[:str(y - 1)].iloc[-1] - 1 if y > 1928 else np.nan, nas=z.iloc[-1] / z.iloc[-A:].max() - 1 if len(z) > A else np.nan, three=x.iloc[-1] / x.asof(pd.Timestamp(y - 2, 1, 1)) - 1 if y > 1930 else np.nan, tight=b.iloc[-1] - b.iloc[-4] if len(b) > 4 and b.index[-1].year == y else np.nan,
                          nxt=n.iloc[-1] / x.iloc[-1] - 1 if n is not None else np.nan, low=fall(pd.concat([x.iloc[-1:], n])) if n is not None else np.nan)
    d = pd.DataFrame(rows).T; now = d.loc[2027]; print("now:", now.round(4).to_dict()); h = d.loc[:2026]; yr = h.index
    C = {"every year": h.gap.notna(), "year 3 of a president's term": yr % 4 == 3, "ends within 2% of the 200-day": h.gap.abs() < .02, "ends below the 200-day": h.gap < 0, "ends 0 to 5% below the 200-day": h.gap.between(-.05, 0), "bill rate up in the last 3 months by 0.2 or more": h.tight >= .2, "bill rate up, S&P under or within 2% of the 200-day": (h.tight >= .2) & (h.gap < .02),
         "up 40% or more in three years": h.three >= .4, "Nasdaq 8% or more below its high": h.nas <= -.08, "Nasdaq 8%+ below its high, S&P within 5% of 200-day": (h.nas <= -.08) & (h.gap > -.05)}
    for k, f in C.items(): s = h[f]; print(f"{k:52s} n={len(s):3d} next year avg {s.nxt.mean():+6.1%} median {s.nxt.median():+6.1%} up {(s.nxt > 0).mean():4.0%} worst {s.nxt.min():+5.0%} | average fall inside the year {s.low.mean():4.0%} | falls of 20%+ {(s.low <= -.2).mean():4.0%}", list(s.index) if len(s) < 14 else "")
    return c


def ranges(f):
    D = pd.read_pickle(f); out = {}; paths = {}
    for n in N:
        R = D["R"][n]; end = pd.Timestamp("2006-12-31") if n == N[0] else R.index[-1]; r = {p: pd.DataFrame({k: t.ret(D["W"][n, k][p].fillna(0.0), R).loc[D["first"][n]:end] for k in KS}) for p in T}; r["SPX"] = pd.DataFrame({0: R["VFINX" if n == N[0] else "SPY"].loc[D["first"][n]:end]}); paths[n] = r
        for p, x in r.items():
            e = (1 + x).cumprod(); st = [i for i in range(len(x) - A) if i == 0 or x.index[i].month != x.index[i - 1].month]
            out[n, p] = pd.DataFrame([dict(start=x.index[i], k=k, ret=e[k].iloc[i + A - 1] / (e[k].iloc[i - 1] if i else 1) - 1, low=fall(e[k].iloc[max(i - 1, 0):i + A])) for i in st for k in x])
    c = {n: None for n in N}; print("\ntwelve months from every month start, eight trading days pooled, before tax")
    allq = {p: pd.concat([out[n, p].assign(era=n) for n in N]) for p in ("CONS", "MOD", "AGG", "VAGG", "SPX")}
    for p, x in allq.items(): print(f"{p:5s}", " ".join(f"{q}%: {x.ret.quantile(q / 100):+.0%}" for q in (5, 25, 50, 75, 95)), f"lose money {(x.ret < 0).mean():.0%}; typical worst fall {x.low.median():.0%}, 1 in 10 worse than {x.low.quantile(.1):.0%}, 1 in 20 {x.low.quantile(.05):.0%}", "| median by era", *(f"{x[x.era == n].ret.median():+.0%}" for n in N))
    print("\ncalendar years, average of eight days")
    for n, ys in ((N[0], (1987, 1990, 1994, 1999, 2000, 2001, 2002, 2003, 2005)), (N[1], (2008, 2011, 2015, 2018, 2019, 2020, 2022, 2023, 2024, 2025, 2026))): print(pd.DataFrame({p: ((1 + x).groupby(x.index.year).prod() - 1).mean(axis=1) for p, x in paths[n].items()}).mul(100).round(0).loc[list(ys)].astype(int).T.to_string())
    r = paths[N[0]]; print("\ntech bust, 24 March 2000 to 31 December 2002:", {p: f"{((1 + x.loc['2000-03-27':'2002-12-31']).prod() - 1).mean():+.0%}, fall {np.mean([fall((1 + x[k].loc['2000-03-27':'2002-12-31']).cumprod()) for k in x]):.0%}" for p, x in r.items()})
    r = paths[N[1]]; print("tech and bonds down, 2022:", {p: f"{((1 + x.loc['2022']).prod() - 1).mean():+.0%}, fall {np.mean([fall((1 + x[k].loc['2022']).cumprod()) for k in x]):.0%}" for p, x in r.items()})
    return allq, c


if __name__ == "__main__":
    c = setups(); X, _ = ranges(sys.argv[1]); pd.to_pickle({"c": c, "X": X}, sys.argv[2])
    from concurrent.futures import ThreadPoolExecutor
    S = ("SPY", "RSP", "QQQ", "SMH", "XLK", "TLT", "IEF", "GLD", "GDX", "DBC", "USO", "HYG", "LQD", "XLP", "XLV", "IWM", "UUP", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "ORCL")
    with ThreadPoolExecutor(6) as ex: P = dict(zip(S, ex.map(lambda s: fetch_yahoo_daily(s, "2y"), S)))
    print("\nnow: year to date, below one-year high, against 10-month average incl. this month")
    for s, p in P.items(): m = p.resample("ME").last(); print(f"{s:5s} {p.iloc[-1] / p.loc[:'2025'].iloc[-1] - 1:+6.1%} {p.iloc[-1] / p.iloc[-A:].max() - 1:+6.1%} {m.iloc[-1] / m.iloc[-10:].mean() - 1:+6.1%}")
