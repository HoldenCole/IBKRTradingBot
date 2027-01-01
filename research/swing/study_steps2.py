"""Entry 156 — older strategies in steps, second round. See research/PREREGISTRATION_156.md.

    python3 -m research.swing.study_steps2
"""
import sys
import numpy as np, pandas as pd
from research.swing import study_concentrated as sc, study_trailing_stop as ts
from research.swing.data import BROAD, INTL, SECTORS, SUBSECTORS, load
from research.swing.lib import rsi, sma
from research.swing.study_bb_sectors_2x import lev_ret as lev2
from research.swing.study_dissect import SIDE, account, engine, entry_rule, exit_rule
from research.swing.study_steps import ok, stats, txt
from research.swing.study_swing_soxl import H as HOLD, world

E3 = (("1999-06", "2006-12"), ("2007-01", "2016-12"), ("2017-01", "2026-12")); E50 = (("1950-02", "1986-12"), ("1987-01", "2006-12"), ("2007-01", "2026-12"))
depth = lambda q: 1.0 if q < 2.5 else .75 if q < 5 else .5


def swing(d, f, rf, scale, ret_from=None, start="1999-06-01"):
    """Two slots of half the account; each trade is 50/75/100% of `scale` slots by RSI(2), raised when deeper. scale None: the plan as it is."""
    days = f.index[f.index >= start]; U = ("SPY", "QQQ"); q = f["quad"].reindex(days).isin(["G", "R"]).values & ~((f["spy_ext200"].between(0, .03)) & (f["rvol20"] > .16)).reindex(days).fillna(False).values
    r = {s: d[(ret_from or {}).get(s, s)]["close"].reindex(days).pct_change().fillna(0).values for s in U}; sig = {s: entry_rule(d[s]) for s in U}; e = {s: sig[s][0].reindex(days).fillna(False).values for s in U}; z = {s: sig[s][1].reindex(days).values for s in U}; x = {s: exit_rule(d[s]).reindex(days).fillna(False).values for s in U}
    b = rf.reindex(days).fillna(0).values; w = dict.fromkeys(U, 0.0); since = {}; a = np.zeros(len(days)); W = np.zeros(len(days)); size = lambda v: .5 if scale is None else .5 * scale * depth(v)
    for i in range(len(days)):
        a[i] = sum(w[s] * (3 * r[s][i] - 2 * (b[i] + .01 / 252) - .0095 / 252) for s in U); W[i] = sum(w.values())
        for s in U:
            if w[s] and (x[s][i] or i - since[s] >= 10): a[i] -= w[s] * SIDE; w[s] = 0.0
        if q[i]:
            for s in sorted((s for s in U if e[s][i]), key=lambda s: z[s][i]):
                t = min(size(z[s][i]), 1 - sum(v for k, v in w.items() if k != s))
                if t > w[s] + 1e-9: since.setdefault(s, i) if w[s] else since.__setitem__(s, i); a[i] -= (t - w[s]) * SIDE; w[s] = t
    return pd.Series(a, index=days), pd.Series(W, index=days)


def table(title, X, eras, same_size=()):
    print("\n" + title); base = next(iter(X)); b, wb = X[base]
    for k, (r, w) in X.items():
        s = [stats(r.loc[p:q]) for p, q in eras]; m = "" if k == base else "".join("Y" if ok(u, stats(b.loc[p:q])) else "-" for u, (p, q) in zip(s, eras)); print(f"  {k:38s}" + "   ".join(txt(u) for u in s) + f"   avg size {w.mean() * 100:4.1f}%  {m}", end="")
        if k in same_size:
            c = [stats(b.loc[p:q] * w.loc[p:q].mean() / wb.loc[p:q].mean()) for p, q in eras]; n = "".join("Y" if u["CAGR"] > v["CAGR"] else "-" for u, v in zip(s, c)); print(f" size {n}\n" + " " * 6 + f"{'now, scaled to the same size':34s}" + "   ".join(txt(v) for v in c), end=""); m += n
        print("   PASS" if m and "-" not in m else "")


def swings():
    V = {"now: half the account a trade": None, "B 25 / 37.5 / 50% by depth": 1.0, "D 33 / 50 / 67% by depth": 4 / 3}; g = list(V)[1:]
    m = world("main"); d, f, rf = m["d"], m["f"], m["rf"]; X = {k: swing(d, f, rf, s) for k, s in V.items()}; ref = account(engine(d, f), rf); print("engine check, largest daily difference from entry 115's engine:", f"{(ref - X['now: half the account a trade'][0]).abs().max():.6%}")
    table("U1 live swing plan at 3x, regime gate on", X, E3, g)
    table("U2 same signals held in 3x chips", {k: swing(d, f, rf, s, {"SPY": "SMH", "QQQ": "SMH"}, "2000-07-01") for k, s in V.items()}, (("2000-07", "2006-12"),) + E3[1:], g); h = world("holdout")
    table("U2 unseen first period, June 1995 to June 2000", {k: swing(h["d"], h["f"], h["rf"], s, {"SPY": "SMH", "QQQ": "SMH"}, h["start"]) for k, s in V.items()}, (HOLD,), g)


def transfer():
    d = load(); T = []
    for s in [t for t in BROAD if t not in ("SPY", "QQQ")] + INTL + SECTORS + SUBSECTORS:
        c = d[s]["close"].dropna(); e, z = entry_rule(d[s]); x = exit_rule(d[s]); e, z, x, v = e.reindex(c.index).values, z.reindex(c.index).values, x.reindex(c.index).values, c.values; i = 200
        while i < len(v):
            if e[i]:
                j = i + 1
                while j < len(v) and not x[j] and j - i < 10: j += 1
                if j < len(v): T.append((s, c.index[i], 0 if z[i] >= 5 else 1 if z[i] >= 2.5 else 2, v[j] / v[i] - 1 - .001))
                i = j
            i += 1
    T = pd.DataFrame(T, columns=["s", "day", "depth", "ret"]); T = T[T.day >= "1999-06-01"]; T["era"] = np.where(T.day < "2007", "1999-2006", np.where(T.day < "2017", "2007-16", "2017-26")); A = T.groupby(["era", "depth"]).ret.agg(["mean", "count"]).unstack(); print("\nU3 average trade at 1x after costs, 20 other ETFs, by RSI(2) at entry")
    for k, a in A.iterrows(): print(f"  {k:10s} 5-10: {a['mean'][0]:+.2%} ({a['count'][0]:.0f})   2.5-5: {a['mean'][1]:+.2%} ({a['count'][1]:.0f})   under 2.5: {a['mean'][2]:+.2%} ({a['count'][2]:.0f})")
    F = T.groupby(["s", "depth"]).ret.mean().unstack(); n = int((F[2] > F[0]).sum()); y = T.groupby([T.day.dt.to_period("W"), "depth"]).ret.mean().unstack(); g = (y[2] - y[0]).dropna(); print(f"  deepest beats shallowest in {n} of {len(F)} funds ({', '.join(F.index[F[2] <= F[0]])} do not); all periods {bool((A['mean'][2] > A['mean'][0]).all())}; TRANSFERS {n >= 14 and bool((A['mean'][2] > A['mean'][0]).all())}\n  weeks with both kinds: {len(g)}, gap {g.mean():+.2%}, t {g.mean() / g.std() * len(g) ** .5:.1f}")


def trends():
    close, r, rf = sc.series(); C = (1 + r).cumprod(); L = lambda k: sc.lev_ret(r, rf, k)
    held = lambda p, x: (p.shift(1).fillna(0) * x + (1 - p.shift(1).fillna(0)) * rf / 252 - p.diff().abs().fillna(0) * SIDE, p)
    on = lambda n: (close > sma(close, n)).astype(float); m = close.resample("ME").last(); mo = lambda n: (m > m.rolling(n).mean()).astype(float).set_axis(sc.snap(m.index, close.index)); spread = lambda s: s[~s.index.duplicated(keep="last")].reindex(close.index).ffill().fillna(0)
    table("U4a 3x S&P 500, daily", {"200-day, all or nothing": held(on(200), L(3)), "five averages in steps": held(sum(on(n) for n in (50, 100, 150, 200, 250)) / 5, L(3)), **{f"  single {n}-day": held(on(n), L(3)) for n in (50, 100, 150, 250)}}, E50)
    table("U4b 3x S&P 500, monthly", {"10-month, all or nothing": held(spread(mo(10)), L(3)), "8 to 12 months in steps": held(spread(sum(mo(n) for n in range(8, 13)) / 5), L(3)), **{f"  single {n}-month": held(spread(mo(n)), L(3)) for n in (8, 9, 11, 12)}}, E50)
    from research.trend_cycle.study_signals import states
    from src.portfolio import trend_cycle as tc
    days = close.index; q = states(tc.to_bars(close, "M")); ent = lambda o, k: (q[o] == k) & (q[o + "_prev"] != k); w = sc.trades_from_bars(ent("tq", 1), q.index, None, ent("tq", 4) & q["tq_prev"].isin([2, 3]), days); mb = tc.to_bars(close, "M"); a10 = mb > mb.rolling(10).mean(); me = pd.Series(False, index=days); me.loc[sc.snap(a10.index[a10.values], days)] = True
    S = {s: ts.simulate(days, L(2), w, s, True, me.values)[0].pct_change().fillna(0) for s in (.2, .25, .3)}; one = pd.Series(1.0, index=days); thirds = sum((1 + S[s]).cumprod() for s in S).pct_change().fillna(0)
    table("U6 2x monthly bet with a trailing stop", {"25% stop, all at once": (S[.25], one), "a third each at 20, 25 and 30%": (thirds, one), "  20% stop": (S[.2], one), "  30% stop": (S[.3], one)}, E50)


def sectors():
    d = load(); px = pd.DataFrame({s: d[s]["close"] for s in SECTORS}).dropna(); rf = d["^IRX"]["close"] / 100; R = lev2(px.pct_change().fillna(0), rf, 2); m = px.resample("ME").last(); mo = lambda n: (m > m.rolling(n).mean()).astype(float).set_axis(sc.snap(m.index, px.index)).reindex(px.index).ffill().fillna(0); c = .001 + .35 / (1000 / 9)
    held = lambda p: ((p.shift(1).fillna(0) * R - p.diff().abs().fillna(0) * c).mean(axis=1), p.mean(axis=1))
    table("U5 nine sector funds at 2x, monthly", {"10-month, all or nothing": held(mo(10)), "8 to 12 months in steps": held(sum(mo(n) for n in range(8, 13)) / 5), **{f"  single {n}-month": held(mo(n)) for n in (8, 9, 11, 12)}}, (("2000-09", "2006-12"),) + E3[1:])


if __name__ == "__main__":
    for k in sys.argv[1:] or ("swings", "transfer", "trends", "sectors"): globals()[k]()
