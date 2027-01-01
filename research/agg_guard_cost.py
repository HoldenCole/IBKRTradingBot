"""Entry 137 — what the 200-day guard costs the Aggressive tier. Descriptive, on matrix v13 cells (3x bonds in both versions).

    python3 -m research.agg_guard_cost
"""
from research.agg_max import go, setup, stats
from research.sell_triggers import np, pd
from research.swing.data import fetch_ohlc

if __name__ == "__main__":
    era = setup(); A = {n: go(e) for n, e in era.items()}; B = {n: go(e, ("P",)) for n, e in era.items()}; L = {n: go(e, ("P",), 1) for n, e in era.items()}
    s = lambda r: f"{stats(r)['CAGR']:+.1%} / {stats(r)['maxDD']:.1%}"
    print("1. no guard | guard at the close | one session late"); [print(f"   {n}: {s(A[n])} | {s(B[n])} | {s(L[n])}") for n in era]
    print("2. years, no guard to guard")
    for n in era:
        y = lambda r: (1 + r).groupby(r.index.year).prod() - 1; a, b = y(A[n]), y(B[n]); d = b - a
        print(f"   {n}: ahead {int((d > .01).sum())}, behind {int((d < -.01).sum())}, same {int((d.abs() <= .01).sum())}; " + ", ".join(f"{k} {a[k]:+.0%}/{b[k]:+.0%}" for k in a.index if abs(d[k]) > .01))
    print("3. $1 without and with the guard since each date, and return a year")
    a, b = A["2007-2026"], B["2007-2026"]
    for d in ("2007", "2010", "2013", "2016", "2019", "2021", "2023"):
        x, z = a.loc[d:], b.loc[d:]; print(f"   {d}: ${(1 + x).prod():,.2f} / ${(1 + z).prod():,.2f}   {stats(x)['CAGR']:+.1%} / {stats(z)['CAGR']:+.1%}   falls {stats(x)['maxDD']:.0%} / {stats(z)['maxDD']:.0%}")
    r = np.log1p(b).cumsum() - np.log1p(a).cumsum(); u = r - r.cummax(); t = u.idxmin(); pk = r.loc[:t].idxmax()
    print(f"   furthest the guard fell behind: {np.expm1(u.min()):.0%}, {pk.date()} to {t.date()}; now {np.expm1(u.iloc[-1]):.0%} from its best relative level")
    print("4. each time it was out in 2025-26: the book held anyway / the defensive book, first to last session out")
    e = era["2007-2026"]; o = (~e["in"].shift(1).reindex(a.index, method="ffill").fillna(True).astype(bool)); g = (o != o.shift(1)).cumsum()
    for _, i in o[o].loc["2025":].groupby(g[o].loc["2025":]).groups.items():
        print(f"   {i[0].date()} to {i[-1].date()}: {(1 + a.loc[i]).prod() - 1:+.1%} / {(1 + b.loc[i]).prod() - 1:+.1%}")
    c = fetch_ohlc("^GSPC", "1985-01-01")["close"]; m = c.rolling(200).mean()
    print("5. selling only after a close further below the average, back in at it: return / fall / 2026, at the close | one session late")
    for k in (0, .01, .02, .03, .05):
        st, out = True, []
        for v in (c / m - 1).values:
            st = st if v != v else False if v < -k else True if v >= 0 else st; out.append(st)
        i = pd.Series(out, index=c.index)
        print(f"   {k:.0%}: " + "   ".join(" | ".join(s(go({**e, "in": i}, ("P",), lag)) + (f" / {(1 + go({**e, 'in': i}, ('P',), lag).loc['2026']).prod() - 1:+.0%}" if n == "2007-2026" else "") for lag in (0, 1)) for n, e in era.items()))
