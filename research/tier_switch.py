"""Entry 149 — hold VAGG instead of AGG only when the weekly trend, the 200-day average and the regime agree. See PREREGISTRATION_149.md.

    python3 -m research.tier_switch
"""
import numpy as np, pandas as pd
from research import half_guard as h
from research.fast_crash import FALLS, fall, sim, yr
from research.sell_triggers import COST, stats
from research.swing.data import fetch_ohlc
from src.portfolio.daily_guard import GUARDED
from src.portfolio.trend_cycle import OSCILLATORS, quadrants, to_bars

N = ("1987-2006", "2007-2026"); RNG = np.random.default_rng(149)


def signals(c):
    """Daily: weekly trend quadrant of the last completed week, and above the 200-day average, both known at that close."""
    w = quadrants(OSCILLATORS["trend"](to_bars(c, "W"))).dropna(); day = pd.Series(c.index, index=c.index); last = day.groupby(c.index.to_period("W-FRI")).max()
    w.index = [last.get(d.to_period("W-FRI")) for d in w.index]; w = w[:-1] if c.index[-1].weekday() < 4 else w
    return w.reindex(c.index).ffill(), c >= c.rolling(200).mean()


def monthly(c):
    m = {k: quadrants(f(to_bars(c, "M"))) for k, f in OSCILLATORS.items()}; return pd.DataFrame(m)


def switched(a, v, on):
    """AGG or VAGG returns by a daily flag already lagged; a switch inside Growth turns over the whole book."""
    on = on.reindex(a.index).fillna(False).astype(bool); flip = on != on.shift(1, fill_value=False); return a.where(~on, v) - flip * 2 * COST, on


def mix_like(a, v, target):
    lo, hi = 0.0, 1.0
    if stats(v)["CAGR"] <= target: return 1.0
    for _ in range(25):
        k = (lo + hi) / 2; lo, hi = (k, hi) if stats(k * v + (1 - k) * a)["CAGR"] < target else (lo, k)
    return hi


if __name__ == "__main__":
    h.ERA = h.load(); c = fetch_ohlc("^GSPC", "1980-01-01")["close"].dropna(); q, up = signals(c); M = monthly(c); txt = lambda s: f"{s['CAGR']:+6.1%} / {s['maxDD']:4.0%} / {s['Sortino']:.2f}"; ok = {k: [] for k in ("T1", "T2", "T3", "C")}; now = []
    for n in N:
        B = {(t, l): sim(h.ERA[t, n], "A", l, half=GUARDED[t]) for t in ("AGG", "VAGG") for l in (0, 1)}; ix = B["AGG", 0].index; act = h.ERA["AGG", n]["act"]; S = sorted(act)
        G = pd.Series([act[S[i]][0] == "G" for i in np.searchsorted(np.array(S, dtype="datetime64[ns]"), ix.values, side="left") - 1], index=ix); me = pd.Series(np.searchsorted(np.array(S, dtype="datetime64[ns]"), ix.values, side="left"), index=ix)
        at = lambda s, l: s.shift(1 + l).reindex(ix, method="ffill").fillna(0).astype(bool)
        def flag(k, l, qq=q):
            f = at((qq != 4) & up if k in ("T1", "T2") else (qq <= 2) & up if k == "T3" else up, l); return (f.groupby(me).transform("first") if k == "T2" else f) & G
        a, v = B["AGG", 0], B["VAGG", 0]; F = [x for x in FALLS if (x[0] < "2007") == (n == N[0])]; mo = lambda r: (1 + r).resample("ME").prod() - 1
        desc = lambda r: "falls " + " ".join(f"{fall(r, *x):+.0%}" for x in F) + f"  months of -20% or worse {int((mo(r) <= -.2).sum())}, worst {mo(r).min():.0%}, worst year {yr(r).min():.0%}"
        print(f"\n{n}\n  AGG        {txt(stats(a))}  {desc(a)}\n  VAGG       {txt(stats(v))}  {desc(v)}")
        for k in ok:
            for l in (0, 1):
                a, v = B["AGG", l], B["VAGG", l]; r, on = switched(a, v, flag(k, l)); s, b = stats(r), stats(a); w = mix_like(a, v, s["CAGR"]); x = stats(w * v + (1 - w) * a); m = [s["CAGR"] >= b["CAGR"] + .01, s["maxDD"] >= b["maxDD"] - .05, s["maxDD"] > x["maxDD"] and s["Sortino"] > x["Sortino"]]; ok[k] += m
                print(f"  {k:2s} {'late ' if l else 'close'}   {txt(s)}  in VAGG {on.mean():.0%}, {int((on != on.shift()).sum() / (len(on) / 252))} switches a year  same-return mix {w:.0%} VAGG {txt(x)}  marks {''.join('Y' if z else '-' for z in m)}" + ("" if l else "  " + desc(r)))
        a, v = B["AGG", 0], B["VAGG", 0]; real = stats(switched(a, v, flag("T1", 0))[0])["CAGR"]; wk = q.dropna(); sh = []
        for d in RNG.integers(60, len(wk) - 60, 1000): sh.append(stats(switched(a, v, flag("T1", 0, pd.Series(np.roll(wk.values, d), index=wk.index).reindex(q.index)))[0])["CAGR"])
        p = np.mean(real > np.array(sh)); ok["T1"].append(p >= .9); print(f"  T1 beats {p:.0%} of random timings (they average {np.mean(sh):+.1%})")
        for i, st in enumerate(S):
            if st < ix[0] or st >= ix[-1]: continue
            d = c.index[c.index <= st][-1]; g = M[M.index.to_period("M") == d.to_period("M")]
            if len(g) and q[d] == 4 and g.cycle.iloc[0] == 3 and g.trend.iloc[0] == 3:
                f = lambda r, k: (lambda e: ((1 + r[(r.index > st) & (r.index <= e)]).prod() - 1) * 100)(S[i + k] if i + k < len(S) else ix[-1]); now.append((n, (st + pd.offsets.MonthEnd(1)).strftime("%Y-%m"), act[st][0], *(f(r, k) for k in (1, 3) for r in (a, v, c.pct_change()))))
    print("\npass, every mark in both eras:", {k: all(x) for k, x in ok.items()})
    d = pd.DataFrame(now, columns=["era", "month", "book", "AGG 1m", "VAGG 1m", "S&P 1m", "AGG 3m", "VAGG 3m", "S&P 3m"]).drop_duplicates("month"); print("\nmonths that began like now\n" + d.round(1).to_string(index=False)); print(d.groupby("era")[list(d.columns[3:])].agg(["mean", "min"]).round(1).T.to_string()); print("S&P 3m up", d.groupby("era")["S&P 3m"].agg(lambda x: f"{(x > 0).sum()} of {len(x)}").to_dict())
    print("now: weekly trend", q.iloc[-1], "above 200-day", bool(up.iloc[-1]), "monthly", M.iloc[-1].to_dict(), c.index[-1].date())
