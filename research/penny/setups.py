"""Entry 173: chart setups on liquid $1 to $5 stocks. See PREREGISTRATION_173.md.

    python3 -W ignore -m research.penny.setups <folder with symbol.csv, split.csv and p*.pkl> [out.pkl]
"""
import glob, re, sys
from multiprocessing import get_context

import numpy as np, pandas as pd

HOLD = (1, 5, 10, 20); NAMES = {1: "Uptrend", 2: "Breakout, 2x volume", 3: "Pullback in uptrend", 4: "Below lower band", 5: "Pop 10%+, 3x volume", 6: "Drop 10%+, 3x volume", 7: "Squeeze breakout", 8: "Within 5% of 1y high", 9: "Uptrend, high volatility", 10: "Uptrend, low volatility"}
ERAS = {"2011-18*": ("2011", "2018"), "2019-22": ("2019", "2022"), "2023-26": ("2023", "2026")}
BAD = re.compile(r"warrant|\bunits?\b|\brights?\b|preferred|preference|\bnotes?\b|debenture|\bbonds?\b|subordinat|%|\bETF\b|\bETN\b|\bfund\b|test issue|when.issued", re.I)


def common(sym):
    s = sym[(sym.is_etf != 1) & (sym.is_test_issue != 1)]; return set(s.act_symbol[~s.security_name.fillna("").str.contains(BAD) & ~s.act_symbol.str.contains(r"[.$\-]")])


def features(g, sp):
    """One ticker's days. Prices are put on one split basis with the running factor f; c (real price) decides the $1 to $5 range."""
    g = g.sort_values("date"); d = g.date.values; c = g.close.values.astype(float); o = g.open.values.astype(float); lo = g.low.values.astype(float); f = np.ones(len(g))
    for e, to, fo in sp: f[d < np.datetime64(e)] *= fo / to if to and fo else 1      # price before a 1-for-25 is worth 25 times as much on today's basis
    C, O, V = pd.Series(c * f), pd.Series(o * f), pd.Series(g.volume.values / f); run = np.concatenate([[0], np.cumsum(np.diff(d) > np.timedelta64(30, "D"))])       # a gap over 30 days starts a new company or listing
    if run[-1]: C, O, V = (pd.Series(x.values) for x in (C, O, V))
    jump = (O / C.shift()).values; bad = (jump > 3) | (jump < 1 / 3); same = run[1:] == run[:-1]; bad[1:] &= same; bad[0] = False; k = pd.Series(run)
    r = lambda s, n, fn, m=None: getattr(s.groupby(k).rolling(n, min_periods=m or n), fn)().values
    m20, m50, sd = r(C, 20, "mean"), r(C, 50, "mean"), r(C, 20, "std"); av = r(V, 20, "mean"); ret = C / C.groupby(k).shift() - 1; dollar = pd.Series(c * g.volume.values); up = ret.clip(lower=0).fillna(0); dn = (-ret.clip(upper=0)).fillna(0); dC = C.groupby(k).diff().fillna(0)
    e = lambda s: s.groupby(k).ewm(alpha=.5, adjust=False).mean().values; rsi = 100 - 100 / (1 + e(dC.clip(lower=0)) / np.maximum(e(-dC.clip(upper=0)), 1e-12)); width = pd.Series(sd / m20); q = width.groupby(k).rolling(120).quantile(.2).values; tight = (width <= q).groupby(k).shift(fill_value=False).values
    age = pd.Series(1, index=C.index).groupby(k).cumsum().values; x = C.values; uptrend = (x > m20) & (x > m50) & (m20 > m50); prevav = pd.Series(av).groupby(k).shift().values; big = V.values >= 3 * prevav
    out = pd.DataFrame({"date": d, "sym": g.act_symbol.values, "c": c, "liq": r(dollar, 20, "median"), "age": age, "vol": r(ret, 20, "std"), 1: uptrend, 2: (x >= r(C, 20, "max")) & (V.values >= 2 * prevav), 3: (x > m50) & (rsi < 10), 4: x < m20 - 2 * sd, 5: (ret.values >= .1) & big, 6: (ret.values <= -.1) & big, 7: tight & (x > m20 + 2 * sd), 8: (age >= 252) & (x >= .95 * r(C, 252, "max"))})
    n = len(g); i = np.arange(n); last = pd.Series(i).groupby(k).transform("max").values; nxt = i + 1; ok = nxt <= last; ent = np.where(ok, O.values[np.minimum(nxt, n - 1)], np.nan); entreal = np.where(ok, o[np.minimum(nxt, n - 1)], np.nan); cb = np.concatenate([[0], np.cumsum(bad)]); end_of_data = END - np.timedelta64(5, "D")
    for h in HOLD:
        j = np.minimum(i + h, last); dead = (i + h > last) & (d[last] < end_of_data); unfinished = (i + h > last) & ~dead; y = C.values[j] / ent - 1; y = np.where(dead & (c[j] < 1), (1 + y) * .7 - 1, y); y = np.where(cb[j + 1] - cb[np.minimum(i + 1, n - 1)] > 0, np.nan, y); y[~ok | unfinished | ~(ent > 0)] = np.nan; out[f"h{h}"] = y
        out[f"bad{h}"] = cb[j + 1] - cb[np.minimum(i + 1, n - 1)] > 0
    out["cost"] = .02 / entreal + .002; return out[(out.c >= 1) & (out.c <= 5) & (out.liq >= 5e6) & (out.age >= 60)]


def part(names): return pd.concat([features(P[n], SPL.get(n, [])) for n in names])


def screen(U, day=None):
    """The day's universe with the setups each stock shows, for a live spread check. A filter, not a signal: nothing passed."""
    day = day or U.date.max(); T = U[U.date == day].copy(); T["setups"] = [", ".join(v for k, v in NAMES.items() if r[k]) for r in T[list(NAMES)].to_dict("records")]
    return T[["sym", "c", "liq", "vol", "setups", *NAMES]].sort_values("liq", ascending=False)


def tstat(x):
    """Mean over days with calendar-month clusters."""
    s = x.groupby(x.index.year * 12 + x.index.month).agg(["sum", "count"]); m = s["sum"].sum() / s["count"].sum(); return m, m / (np.sqrt((((s["sum"] - m * s["count"]) ** 2).sum())) / s["count"].sum())


if __name__ == "__main__":
    src = sys.argv[1]; sym = pd.read_csv(src + "/symbol.csv", keep_default_na=False, na_values=[""]); keep = common(sym); px = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob(src + "/p20*.pkl"))]); px = px[px.act_symbol.isin(keep) & (px.close > 0) & (px.open > 0)]; px["date"] = pd.to_datetime(px.date).values.astype("datetime64[D]").astype("datetime64[ns]"); END = px.date.max().to_datetime64()
    P = dict(list(px.groupby("act_symbol"))); s = pd.read_csv(src + "/split.csv", keep_default_na=False, na_values=[""]); SPL = {k: list(zip(g.ex_date, g.to_factor, g.for_factor)) for k, g in s.groupby("act_symbol")}; names = sorted(P)
    with get_context("fork").Pool(4) as p: U = pd.concat(p.map(part, [names[i::40] for i in range(40)], chunksize=1), ignore_index=True)
    rank = U.groupby("date").vol.rank(pct=True); U[9] = U[1] & (rank > 2 / 3); U[10] = U[1] & (rank <= 1 / 3); U.to_pickle(sys.argv[2]) if len(sys.argv) > 2 else None
    print(f"{len(names)} tickers, {len(U):,} stock-days, {U.sym.nunique()} stocks, median {U.groupby('date').size().median():.0f} a day; round-trip cost, median {U.cost.median():.2%}"); print("stocks a day by year:", U.groupby([U.date.dt.year, "date"]).size().groupby(level=0).median().astype(int).to_dict())
    print("dropped as data errors, 20-day hold:", int(U.bad20.sum()), f"({U.bad20.mean():.2%})")
    for h in HOLD:
        y = f"h{h}"; Z = U[U[y].notna()]; base = Z.groupby("date")[y].mean(); bn = (Z[y] - Z.cost).groupby(Z.date).mean()
        print(f"\nHOLD {h} day{'s' * (h > 1)}: average per trade after costs / above the universe (t) | whole-universe line first"); print(f"  {'Every stock':26s}" + "   ".join(f"{e}: {bn[a:b].mean():+6.2%}                " for e, (a, b) in ERAS.items()))
        for k, nm in NAMES.items():
            T = Z[Z[k]]; T = T.assign(net=T[y] - T.cost); day = T.groupby("date").net.mean(); ex = T.groupby("date")[y].mean() - base.reindex(day.index); line, good = [], []
            for e, (a, b) in ERAS.items(): m, t = tstat(ex[a:b]); line.append(f"{e}: {day[a:b].mean():+6.2%} / {m:+6.2%} (t {t:+4.1f})"); good.append(day[a:b].mean() > 0 and m > 0 and t >= 2)
            C = T[T.date >= "2019"]; trim = C[C.net <= C.net.quantile(.99)].groupby("date").net.mean().mean(); ok = good[1] and good[2] and trim > 0
            print(f"  {nm:26s}" + "   ".join(line) + f" | n {len(C):6d} median {C.net.median():+6.2%} win {(C.net > 0).mean():3.0%} worst 1 in 20 {C.net.quantile(.05):+4.0%} without best 1% {trim:+6.2%}{'  PASS' if ok else ''}")
    print("\nINFORMATION ONLY, average per trade by day, 2019-22 / 2023-26: before costs | with a 1-cent spread and 0.05% | sold short at the full cost, no borrowing fee | worst short")
    for h in HOLD:
        y = f"h{h}"; A = U[(U.date >= "2019") & U[y].notna()]; ent = .02 / (A.cost - .002); two = lambda x, T: "{:+6.2%} / {:+6.2%}".format(*[x.groupby(T.date).mean()[a:b].mean() for a, b in list(ERAS.values())[1:]])
        for k, nm in {0: "Every stock", **NAMES}.items(): T = A if not k else A[A[k]]; e = ent.reindex(T.index); print(f"  {h:2d} days {nm:26s}{two(T[y], T)} | {two(T[y] - .01 / e - .0005, T)} | {two(-T[y] - T.cost, T)} | {-T[y].max():+.0%}")
