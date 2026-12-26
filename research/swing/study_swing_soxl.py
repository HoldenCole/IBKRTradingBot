"""Entry 125 — a good way to swing SOXL. See PREREGISTRATION_125.md.

    python3 -m research.swing.study_swing_soxl            # candidates and verdicts
    python3 -m research.swing.study_swing_soxl C2 C9      # the checks, for the benchmark and the ones named
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.swing.data import CACHE, fetch_ohlc, load  # noqa: E402
from research.swing.lib import daily_features, perf, rsi, sma  # noqa: E402
from research.swing.study_3x_family import read  # noqa: E402
from research.swing.study_dissect import SIDE, account, engine, entry_rule  # noqa: E402

END = "2026-11-30"
P = {"A 2000-06": ("2000-07-01", "2006-12-31"), "B 2007-16": ("2007-01-01", "2016-12-31"), "C 2017-26": ("2017-01-01", END)}
H = ("1995-06-01", "2000-06-30")
NAMES = {"V3": "benchmark: SPY/QQQ dips in SOXL", "C1": "chips' own dips, full slot", "C2": "SPY, QQQ and chip dips", "C3": "agreement with chips",
         "C4": "size by volatility", "C5": "chips' own exit", "C6": "chips above 200-day only", "C7": "50-day breakout", "C8": "half dips, half breakout",
         "C9": "all in on one signal"}


def world(kind):
    """main: SPY/QQQ signals and SMH; holdout: index signals and ^SOX, under the same names; real: main, holding SOXL."""
    raw = {k: v[v.index <= END] for k, v in load().items()}
    feats = daily_features(raw)
    rf = (raw["^IRX"]["close"] / 100 / 252).reindex(feats.index).ffill().fillna(0.0)
    d, w = dict(raw), {"start": "2000-07-01", "lev": None}
    if kind == "holdout":
        d.update({"SPY": raw["^GSPC"], "QQQ": raw["^NDX"], "SMH": pd.read_csv(CACHE / "ohlc_^SOX.csv", index_col=0, parse_dates=True).loc[:H[1]]})
        feats = feats.loc[:H[1]]; w["start"] = H[0]
    d["HOLD"] = d["SMH"]
    if kind == "real":
        if not (CACHE / "lev3_SOXL.csv").exists():
            fetch_ohlc("SOXL", "2010-03-01").to_csv(CACHE / "lev3_SOXL.csv")
        d["HOLD"] = read("SOXL").loc[:END]; w.update(start="2011-06-01", lev=1)
    return {**w, "d": d, "f": feats, "rf": rf}


def breakout(w):
    d, f = w["d"], w["f"]
    c = d["SMH"]["close"]
    hi, lo = c >= c.rolling(50).max(), c <= c.rolling(20).min()
    days = f.index[f.index >= w["start"]]
    hi, lo = hi.reindex(days).fillna(False).values, lo.reindex(days).fillna(False).values
    ok = f["quad"].reindex(days).isin(["G", "R"]).values
    r = d["HOLD"]["close"].reindex(days).pct_change().fillna(0.0).values
    rf = w["rf"].reindex(days).fillna(0.0).values
    a, on, n = np.zeros(len(days)), False, 0
    for i in range(len(days)):
        if on:
            a[i] = r[i] if w["lev"] == 1 else 3 * r[i] - 2 * (rf[i] + 0.01 / 252) - 0.0095 / 252
        if on and lo[i]:
            on = False; a[i] -= SIDE
        elif not on and hi[i] and ok[i]:
            on = True; a[i] -= SIDE; n += 1
    return pd.Series(a, index=days), n


def run(w, name, rsi_max=10, max_hold=10, random_p=None, seed=0):
    """Daily account returns and the number of trades."""
    if name in ("C7", "C8"):
        b, n = breakout(w)
        if name == "C7":
            return b, n
        v, m = run(w, "V3")
        g = lambda s: (1 + s).groupby(s.index.to_period("M")).cumprod()  # noqa: E731
        eq = 0.5 * g(v) + 0.5 * g(b); prev = eq.groupby(eq.index.to_period("M")).shift(1).fillna(1.0)
        return eq / prev - 1, n + m
    c = w["d"]["SMH"]["close"]
    kw = dict(universe=("SPY", "QQQ"), slots=2)
    if name == "C1":
        kw = dict(universe=("SMH",), slots=1)
    elif name == "C2":
        kw = dict(universe=("SPY", "QQQ", "SMH"), slots=2)
    elif name == "C3":
        kw["veto"] = ~(rsi(c, 2) < 10)
    elif name == "C4":
        kw["size"] = (0.40 / (c.pct_change().rolling(20).std() * np.sqrt(252))).clip(upper=1.0)
    elif name == "C5":
        kw["exit_from"] = "SMH"
    elif name == "C6":
        kw["veto"] = ~(c > sma(c, 200))
    elif name == "C9":
        kw["slots"] = 1
    res = engine(w["d"], w["f"], ret_from={s: "HOLD" for s in kw["universe"]}, start=w["start"], rsi_max=rsi_max, max_hold=max_hold,
                 random_p=random_p, seed=seed, **kw)
    return account(res, w["rf"], lev_override=w["lev"]), len(res["trades"])


def candidates():
    main_, hold = world("main"), world("holdout")
    rows = {}
    for k, lab in NAMES.items():
        a, n = run(main_, k); h, nh = run(hold, k)
        rows[k] = {**{p: perf(a.loc[x:y]) for p, (x, y) in P.items()}, "H 1995-00": perf(h), "all A-C": perf(a), "n": n, "nh": nh}
    print("cells: CAGR / maximum drawdown; 3x synthetic, 9 bp a side\n")
    cols = [*P, "H 1995-00", "all A-C"]
    print(f"{'':36s}" + "".join(f"{c:>15s}" for c in cols) + "   trades A-C, H")
    for k, r in rows.items():
        print(f"{k} {NAMES[k]:33s}" + "".join(f"{r[c]['CAGR']:+8.1%}{r[c]['maxDD']:+7.0%}" for c in cols) + f"   {r['n']:4d} {r['nh']:4d}")
    print("\nverdicts:")
    b = rows["V3"]; four = cols[:4]
    for k in list(NAMES)[1:]:
        r = rows[k]
        up = all(r[c]["CAGR"] > b[c]["CAGR"] for c in four)
        v = ("UPGRADE" if up and all(r[c]["maxDD"] >= b[c]["maxDD"] for c in four) else
             "HIGHER-RETURN OPTION" if up and all(r[c]["maxDD"] >= -0.60 for c in four) else "no")
        lost = [c for c in four if r[c]["CAGR"] <= b[c]["CAGR"]]
        print(f"   {k} {NAMES[k]:28s} {v}" + (f" (return not higher in {', '.join(lost)})" if lost else ""))


def money(a, first=1000.0, monthly=150.0):
    """Ending balance and total paid in, with a deposit on the first day of each month."""
    bal, paid, last = first, first, a.index[0].to_period("M")
    for d, r in a.items():
        if d.to_period("M") != last:
            bal += monthly; paid += monthly; last = d.to_period("M")
        bal *= 1 + r
    return bal, paid


def checks(names):
    main_, real = world("main"), world("real")
    days = main_["f"].loc[main_["start"]:].index
    for k in ["V3", *names]:
        a, _ = run(main_, k); print(f"\n{k} {NAMES[k]}: CAGR A-C {perf(a)['CAGR']:+.1%}")
        if k not in ("C7", "C8"):
            u = ("SMH",) if k == "C1" else ("SPY", "QQQ", "SMH") if k == "C2" else ("SPY", "QQQ")
            f = np.mean([entry_rule(main_["d"][s])[0].reindex(days).fillna(False).mean() for s in u])
            cg = np.array([perf(run(main_, k, random_p=f, seed=s)[0])["CAGR"] for s in range(200)])
            print(f"   1. random entries: median {np.median(cg):+.1%}, 95th percentile {np.percentile(cg, 95):+.1%}, best {cg.max():+.1%}: "
                  f"{'beats' if perf(a)['CAGR'] > np.percentile(cg, 95) else 'does not beat'} the 95th")
            if k != "V3":
                g = {(r, m): (perf(run(main_, k, r, m)[0])["CAGR"], perf(run(main_, "V3", r, m)[0])["CAGR"]) for r in (5, 10, 15) for m in (5, 10, 15)}
                print(f"   2. neighbours above the benchmark: {sum(x > y for x, y in g.values())} of 9: "
                      + ", ".join(f"RSI<{r}/{m}d {x:+.0%} vs {y:+.0%}" for (r, m), (x, y) in g.items()))
        q, n = run(real, k); yr = (1 + q).groupby(q.index.year).prod() - 1; bal, paid = money(q)
        print(f"   3. real SOXL from June 2011: CAGR {perf(q)['CAGR']:+.1%} maxDD {perf(q)['maxDD']:+.0%}, {n} trades, losing years {(yr < 0).sum()} of {len(yr)}, "
              f"worst year {yr.min():+.0%}; $1,000 + $150 a month: ${bal:,.0f} from ${paid:,.0f} paid in")


def practice():
    """Added after the results (descriptive): the benchmark's trades in the real SOXL, filled at the close or at the next open."""
    w = world("real"); f = w["d"]["HOLD"]
    res = engine(w["d"], w["f"], ret_from={"SPY": "HOLD", "QQQ": "HOLD"}, start=w["start"]); t = res["trades"]
    nxt = f["open"].shift(-1); c = f["close"]
    r = pd.Series([c[x] / c[e] - 1 - 2 * SIDE for e, x in zip(t.entry, t.exit)], index=t.exit)
    late = pd.Series([nxt.get(x, np.nan) / nxt[e] - 1 - 2 * SIDE for e, x in zip(t.entry, t.exit)], index=t.exit)
    last = pd.Series([nxt.get(x, np.nan) / c[e] - 1 - 2 * SIDE for e, x in zip(t.entry, t.exit)], index=t.exit)
    hold = pd.Series([len(x) for x in t.rets])
    print(f"\n=== Added after the results: the benchmark in the real SOXL, June 2011 on ===\n   {len(t)} trades, {len(t) / (len(res['days']) / 252):.0f} a year, "
          f"median hold {hold.median():.0f} sessions, in the market {(sum(res['expo'].values()) > 0).mean():.0%} of days")
    for lab, x in (("bought and sold at the close", r), ("both at the next open", late), ("bought at the close, sold next open", last)):
        x = x.dropna(); print(f"   {lab:38s} mean {x.mean():+.2%}, won {(x > 0).mean():.0%}, average win {x[x > 0].mean():+.1%}, average loss {x[x <= 0].mean():+.1%}, "
                              f"worst {x.min():+.0%}, best {x.max():+.0%}, half-slot compounded {(1 + x / 2).prod() ** (1 / (len(res['days']) / 252)) - 1:+.1%} a year")
    a = account(res, w["rf"], lev_override=1); eq = (1 + a).cumprod(); dd = eq / eq.cummax() - 1; lo = dd.idxmin()
    under = (dd < 0).astype(int); runs = under.groupby((under == 0).cumsum()).sum()
    print(f"   worst fall {dd.min():+.0%}: from {eq.loc[:lo].idxmax().date()} to {lo.date()}; longest time below a previous high {runs.max() / 252:.1f} years; now {dd.iloc[-1]:+.0%}")
    print("   by year: " + ", ".join(f"{y} {v:+.0%}" for y, v in ((1 + a).groupby(a.index.year).prod() - 1).items()))


if __name__ == "__main__":
    if sys.argv[1:] == ["practice"]:
        practice()
    else:
        checks([x for x in sys.argv[1:] if x != "V3"]) if len(sys.argv) > 1 else candidates()
