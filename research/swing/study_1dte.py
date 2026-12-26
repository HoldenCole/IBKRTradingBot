"""Entry 126 — one-day options on the big mean-reversion setups. See PREREGISTRATION_126.md.

    python3 -m research.swing.study_1dte
"""
from __future__ import annotations

import sys
from math import erfc, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.swing.data import CACHE, fetch_ohlc, load  # noqa: E402
from research.swing.lib import bollinger, daily_features, rsi, sma  # noqa: E402

FEE, SLIP = 0.0065, 0.02          # per share: $0.65 a contract; closing an in-the-money leg at expiry
SETUPS = {"S1": "swing dip (live rule)", "S2": "1%+ below the band", "S3": "3-day drop 5%+", "S4": "5-day drop 2+ sigma"}
STRUCT = {"O1": "ATM call", "O2": "1% OTM call", "O3": "call spread 0/+2%", "O4": "put credit spread 0/-2%"}
HALF = {"08-16": ("2008-01-01", "2016-12-31"), "17-25": ("2017-01-01", "2025-12-31")}


def setups(c, gate=None):
    _, _, lo, _, _ = bollinger(c, 20, 2.0)
    lr = np.log(c).diff(); sig = lr.rolling(60).std().shift(5)
    s1 = (rsi(c, 2) < 10) & ((c < lo) | (c > sma(c, 200)))
    out = pd.DataFrame({"S1": s1 if gate is None else s1 & gate.reindex(c.index).fillna(False).astype(bool), "S2": c <= lo * 0.99,
                        "S3": c / c.shift(3) - 1 <= -0.05, "S4": np.log(c / c.shift(5)) / (sig * sqrt(5)) <= -2})
    return out.fillna(False)


class Chain:
    def __init__(self, sym, days):
        q = pd.read_parquet(CACHE / "options_eod" / f"{sym}_short.parquet", columns=["date", "expiration", "strike", "type", "bid", "ask"])
        q = q[(q.bid >= 0) & (q.ask > 0) & (q.ask >= q.bid) & q.date.isin(days)]
        pos = pd.Series(np.arange(len(days)), index=days)
        last = days[np.clip(days.searchsorted(q.expiration, side="right") - 1, 0, None)]     # Saturday expiries settle on Friday
        q["n"] = pos.reindex(last).values - pos.reindex(q.date).values
        q["call"] = q.type.astype(str).str.lower().str.startswith("c")
        q = q[(q.n >= 0) & (q.n <= 5)]
        self.g = {k: v.set_index("strike")[["bid", "ask"]].sort_index() for k, v in q.groupby(["date", "n", "call"])}
        self.n = q[q.n > 0].groupby("date").n.unique().map(sorted).to_dict()

    def side(self, d, n, call):
        x = self.g.get((d, n, call))
        return None if x is None else x[~x.index.duplicated()]


def legs(kind, x, S):
    """[(strike, +1 long / -1 short)], or None if the strikes are missing or too far from target."""
    def near(t):
        k = x.index[np.abs(x.index.values - t).argmin()]
        return k if abs(k - t) <= 0.006 * S else None
    a = near(S)
    if a is None:
        return None
    if kind == "O1":
        return [(a, 1)]
    if kind == "O2":
        b = near(1.01 * S); return None if b is None or b <= a else [(b, 1)]
    b = near(1.02 * S if kind == "O3" else 0.98 * S)
    if b is None or b == a:
        return None
    return [(a, 1), (b, -1)] if kind == "O3" else [(a, -1), (b, 1)]


def trade(ch, close, kind, d, n, hold):
    """Return on money at risk; hold = sessions to keep it (hold == n means to expiry)."""
    call = kind != "O4"; S = close[d]; x = ch.side(d, n, call)
    if x is None:
        return None
    lg = legs(kind, x, S)
    if lg is None or any((x.ask if s > 0 else x.bid)[k] <= 0 for k, s in lg):
        return None
    cost = sum(x.ask[k] if s > 0 else -x.bid[k] for k, s in lg) + FEE * len(lg)
    e = close.index[close.index.get_loc(d) + hold]
    if hold == n:
        out = 0.0
        for k, s in lg:
            v = max(close[e] - k, 0) if call else max(k - close[e], 0)
            out += s * v - ((SLIP + FEE) if v > 0 else 0)
    else:
        y = ch.side(e, n - hold, call)
        if y is None or any(k not in y.index for k, _ in lg):
            return None
        out = sum(y.bid[k] if s > 0 else -y.ask[k] for k, s in lg) - FEE * len(lg)
    risk = cost if kind != "O4" else abs(lg[0][0] - lg[1][0]) + cost
    return None if risk <= 0 else ((out - cost) / risk, risk, cost)


def run_symbol(sym, days_all, gate, irx):
    """Every feasible trade on every day, flagged by setup."""
    c = days_all["raw"]; f = setups(days_all["adj"], gate)
    ch = Chain(sym, c.index); up = (days_all["adj"] > sma(days_all["adj"], 5)).values
    r = days_all["adj"].pct_change().fillna(0).values; fin = 2 * (irx.reindex(c.index).ffill().values / 100 / 252 + 0.01 / 252) + 0.0095 / 252
    rows = []
    for i, d in enumerate(c.index):
        ns = [n for n in ch.n.get(d, []) if i + n < len(c)]
        for h, n in (("H1", 1 if 1 in ns else None), ("H2", next((n for n in ns if n >= 2), None))):
            if n is None:
                continue
            hold = n if h == "H1" else next((k for k in range(1, n) if up[i + k]), n)
            etf3 = np.prod(1 + 3 * r[i + 1:i + hold + 1] - fin[i + 1:i + hold + 1]) - 1 - 0.0018
            for o in STRUCT:
                t = trade(ch, c, o, d, n, hold)
                if t:
                    rows.append({"date": d, "sym": sym, "h": h, "o": o, "ret": t[0], "risk": t[1], "cost": t[2], "S": c[d], "hold": hold, "etf3": etf3,
                                 "sd": days_all["adj"].pct_change().rolling(20).std().iloc[i] if o == "O1" and h == "H1" else np.nan,
                                 **{s: bool(f[s].iloc[i]) for s in SETUPS}})
    return pd.DataFrame(rows)


def tstat(x):
    d = x.groupby("date").ret.mean(); return d.mean() / (d.std(ddof=1) / sqrt(len(d))) if len(d) > 2 else np.nan


def money(t, col, share=0.25, whole=True):
    """$1,000 plus $150 a month, one trade at a time per date and symbol."""
    bal, paid, last, low, peak = 1000.0, 1000.0, t.date.min().to_period("M"), 0.0, 1000.0
    for d, g in t.sort_values("date").groupby("date"):
        k = (d.to_period("M") - last).n; bal += 150 * k; paid += 150 * k; peak += 150 * k; last = d.to_period("M")
        pl = 0.0
        for x in g.itertuples():
            stake = share * bal
            if whole:
                stake = int(stake // (x.risk * 100)) * x.risk * 100
            pl += stake * getattr(x, col)
        bal += pl; peak = max(peak, bal); low = min(low, bal / peak - 1)
    return bal, paid, low


def part_b(charged):
    print("\n=== Part B. Single stocks: the most a next-day ATM call could cost and break even (x 0.4 x 20-day volatility) ===")
    P = {"12-19": ("2012-01-01", "2019-12-31"), "20-26": ("2020-01-01", "2026-11-30")}
    raw = load(); fe = daily_features(raw); gate = fe.quad.isin(["G", "R"]) & ~(fe.spy_ext200.between(0, .03) & (fe.rvol20 > .16))
    acc = []
    for s in ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "TSLA", "AMD"):
        c = fetch_ohlc(s, "2010-06-01")["close"]; f = setups(c, gate); sd = c.pct_change().rolling(20).std(); nx = c.shift(-1) / c - 1
        acc.append(pd.DataFrame({"sym": s, "m": nx.clip(lower=0) / (0.4 * sd), "nx": nx, **{k: f[k] for k in ("S1", "S2", "S4")}}).loc["2012":"2026-11-30"].dropna())
    a = pd.concat(acc)
    for k in ("S1", "S2", "S4"):
        x = a[a[k]]; h = {p: x.loc[(x.index >= u) & (x.index <= v)] for p, (u, v) in P.items()}
        ok = all(len(v) >= 30 and v.m.mean() >= 1.2 * charged[k] for v in h.values())
        print(f"   {k} {SETUPS[k]:24s} n {len(x):5d}  next day {x.nx.mean():+.2%}  break-even multiple {x.m.mean():.2f} ("
              + ", ".join(f"{p} {v.m.mean():.2f}" for p, v in h.items()) + f"); SPY/QQQ were charged {charged[k]:.2f}: {'WORTH BUYING DATA FOR' if ok else 'no'}")
        print("        by stock: " + ", ".join(f"{s} {g.m.mean():.2f} ({len(g)})" for s, g in x.groupby("sym")))
    print(f"   every day: break-even multiple {a.m.mean():.2f}")


def main():
    raw = load(); fe = daily_features(raw)
    gate = fe.quad.isin(["G", "R"]) & ~(fe.spy_ext200.between(0, .03) & (fe.rvol20 > .16))
    T = []
    for s in ("SPY", "QQQ"):
        o = raw[s] if "raw_close" in raw[s] else fetch_ohlc(s, "2006-01-01")
        d = pd.DataFrame({"raw": o["raw_close"], "adj": o["close"]}).loc["2006":"2025-12-31"]
        T.append(run_symbol(s, d, gate, raw["^IRX"]["close"]))
    T = pd.concat(T); T.to_pickle(CACHE / "options_eod" / "trades_126.pkl")
    print("returns are on money at risk, after spread and fees; t uses one average per date\n")
    res = []
    for h in ("H1", "H2"):
        for s in SETUPS:
            for o in STRUCT:
                b = T[(T.h == h) & (T.o == o)]; x = b[b[s]]; y = b[~b[list(SETUPS)].any(axis=1)]
                hv = [x[(x.date >= u) & (x.date <= v)] for u, v in HALF.values()]
                t = tstat(x) if len(x) else np.nan
                res.append({"h": h, "setup": s, "struct": o, "dates": x.date.nunique(), "mean": x.ret.mean(), "win": (x.ret > 0).mean(), "t": t,
                            "h1": hv[0].ret.mean(), "h2": hv[1].ret.mean(), "n1": hv[0].date.nunique(), "n2": hv[1].date.nunique(),
                            "other": y.ret.mean(), "etf3": x.etf3.mean(), "p": erfc(t / sqrt(2)) / 2 if t == t else 1.0})
    R = pd.DataFrame(res); od = R.p.sort_values(); hol = (od * np.arange(len(od), 0, -1)).cummax().clip(upper=1); R["holm"] = hol
    both = (R.h1 > 0) & (R.h2 > 0)
    R["verdict"] = np.where(R.dates < 30, "too few", np.where(both & (R.holm < .05), "PASS", np.where(both & (R.t >= 2), "LEAD", "no")))
    for h, lab in (("H1", "one day, expiring the next session"), ("H2", "nearest expiry 2-5 sessions out")):
        print(f"=== {h}: {lab} ===")
        for r in R[R.h == h].itertuples():
            print(f"   {r.setup} {SETUPS[r.setup]:22s} {STRUCT[r.struct]:24s} dates {r.dates:4d}  mean {r.mean:+7.1%}  win {r.win:4.0%}  t {r.t:+5.2f}  "
                  f"08-16 {r.h1:+7.1%} ({r.n1})  17-25 {r.h2:+7.1%} ({r.n2})  other days {r.other:+6.1%}  3x ETF {r.etf3:+5.2%}  {r.verdict}")
    R.drop(columns=["p"]).to_csv(ROOT / "research" / "swing" / "one_day_options_results.csv", index=False, float_format="%.4f")
    a = T[(T.h == "H1") & (T.o == "O1")].copy(); a["mult"] = a.cost / (a.S * 0.4 * a.sd)
    charged = {s: a[a[s]].mult.mean() for s in SETUPS}
    print("\nwhat the market charged for the next-day ATM call (x 0.4 x 20-day volatility):", {s: round(v, 2) for s, v in charged.items()}, "every day", round(a.mult.mean(), 2))
    for r in R[R.verdict.isin(["PASS", "LEAD"])].itertuples():
        x = T[(T.h == r.h) & (T.o == r.struct) & T[r.setup]]
        for lab, col, w in (("options, whole contracts", "ret", True), ("options, any size", "ret", False), ("3x ETF, same trades, half the account", "etf3", False)):
            b, p, lo = money(x, col, share=0.5 if col == "etf3" else 0.25, whole=w)
            print(f"   {r.h} {r.setup} {r.struct} {lab:40s} ${b:,.0f} from ${p:,.0f} paid in, worst fall {lo:+.0%}")
    part_b(charged)


if __name__ == "__main__":
    main()
