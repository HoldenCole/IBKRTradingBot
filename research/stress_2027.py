"""Stress tests and scenarios for 2027, matrix v21, from the actual position on 23 December 2026. Descriptive (user request).

shocks: one-off moves on the books as they would be held. crashes: eleven past sell-offs replayed for up to a year.
sweep: today's position carried through the twelve months after every third month end since 1987, rules running.
In each, "January" starts from the position as it is and "rally" from 100% QLD after a 12% rise in the S&P 500.

    python3 -m research.stress_2027 shocks | crashes <file> | sweep <file> | report <crashes file> <sweep file>
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import crash_replay as cr, timing as t
from research.nasdaq_guard import under

t.GUARDED = {**t.GUARDED, "AGG": .5}; YEAR = 252; B = ("VAGG", "AGG", "HALF", "MOD", "SPY"); LAB = {"VAGG": "Very Aggressive", "AGG": "Aggressive", "HALF": "Half Aggressive, half Moderate", "MOD": "Moderate", "SPY": "S&P 500"}
PEAKS = {"1987 crash": "1987-08-25", "1990 oil and recession": "1990-07-16", "1994 rate shock": "1994-01-31", "1998 Russia and LTCM": "1998-07-17", "2000 tech bust": "2000-03-24", "2007-08 credit crisis": "2007-10-09", "2011 debt scare": "2011-07-22", "2018 Q4 rate scare": "2018-09-20", "2020 Covid": "2020-02-19", "2022 inflation": "2022-01-03", "2025 tariffs": "2025-02-19"}
BOOK = {"AGG December, now": dict(QLD=.75, SHY=.231, ERY=.019), "AGG January 60/40": dict(SHY=.3075, QLD=.30, GDX=.12, TLT=.10, TMF=.06, QQQ=.06, SCO=.03, ERY=.0225), "AGG 100% QLD": dict(QLD=1), "MOD January 60/40": dict(SHY=.305, QQQ=.21, TLT=.14, GLD=.12, IEF=.09, XLP=.06, SPY=.04, SCO=.02, ERY=.015), "MOD all Growth": dict(QQQ=.7, IEF=.3), "VAGG 100% TQQQ": dict(TQQQ=1)}
# moves of the underlying: S&P 500, Nasdaq-100, long Treasuries, 7 to 10 year, gold, miners, oil, energy shares, staples
SHOCK = {"Nasdaq -10% in a day": (-.07, -.10, .015, .008, 0, -.03, -.03, -.05, -.03), "1987-size day, everything -20%": (-.20, -.20, .03, .02, 0, -.15, -.05, -.18, -.15), "Long yields +1 point in a month": (-.05, -.08, -.14, -.07, -.05, -.10, 0, 0, -.03), "Stocks and bonds both fall": (-.10, -.15, -.10, -.05, -.05, -.12, .10, .05, -.05), "AI breaks, money moves elsewhere": (-.08, -.20, .03, .02, .03, .03, 0, .03, .05)}


def shocks():
    for s, (sp, nd, tl, ie, au, gd, oil, en, st) in SHOCK.items():
        m = dict(SPY=sp, QQQ=nd, QLD=2 * nd, TQQQ=3 * nd, TLT=tl, TMF=3 * tl, IEF=ie, GLD=au, GDX=gd, SCO=-2 * oil, ERY=-2 * en, XLP=st, SHY=0); v = {b: sum(w * m[f] for f, w in q.items()) for b, q in BOOK.items()}; v["HALF January 60/40"] = .5 * v["AGG January 60/40"] + .5 * v["MOD January 60/40"]; v["HALF all Growth"] = .5 * v["AGG 100% QLD"] + .5 * v["MOD all Growth"]
        print(f"{s:36s}" + "  ".join(f"{b} {x:+.1%}" for b, x in v.items()))


def job(a):
    k, lag, u = a; q = cr.play((k, lag, u))[1]; r = {x: q["now", x].values for x in ("AGG", "VAGG", "MOD")}; h = cr.history(k, cr.NOW)[0]; r["SPY"] = h["SPY"].fillna(0).values; r["QQQ"] = h["QQQ"].fillna(0).values; r["TLT"] = h["TLT"].fillna(0).values; n = min(len(r["AGG"]), len(r["SPY"])); return a, {x: v[:n][:YEAR] for x, v in r.items()}


def run(jobs, file):
    cr.ready(); cr.VERSIONS = {"now": lambda c, z: under(c)}
    with get_context("fork").Pool(4) as p: X = dict(p.imap_unordered(job, jobs, chunksize=1))
    pd.to_pickle(X, file); print(len(X), "replays")


def curve(r, b): f = lambda x: np.r_[1.0, np.cumprod(1 + r[x])]; return .5 * f("AGG") + .5 * f("MOD") if b == "HALF" else f(b)


def fall(q): return (q / np.maximum.accumulate(q) - 1).min()


def report(cf, sf):
    X = pd.read_pickle(cf)
    for u in (0, 1):
        print(f"\nPast sell-offs {'from 100% QLD after a rally' if u else 'on the January portfolio'}: worst fall within a year / after twelve months, average of four start dates")
        for k in PEAKS: print(f"  {k:26s}" + "   ".join(f"{b} {np.mean([fall(curve(X[k, l, u], b)) for l in cr.LAGS]):4.0%} / {np.mean([curve(X[k, l, u], b)[-1] - 1 for l in cr.LAGS]):+4.0%}" for b in B))
    X = pd.read_pickle(sf); rows = []
    for (k, _, u), r in X.items(): rows += [dict(k=k, u=u, b=b, ret=(q := curve(r, b))[-1] - 1, low=fall(q), under=q.min() - 1) for b in B] + [dict(k=k, u=u, b=b, ret=curve(r, b)[-1] - 1, low=fall(curve(r, b)), under=0) for b in ("QQQ", "TLT")]
    D = pd.DataFrame(rows); W = D[D.u == 0].pivot(index="k", columns="b", values="ret"); L = D[D.u == 0].pivot(index="k", columns="b", values="low")
    for u in (0, 1):
        print(f"\nToday's {'rules from 100% QLD' if u else 'position'} through {len(W)} twelve-month stretches")
        for b in B: v = D[(D.u == u) & (D.b == b)]; print(f"  {LAB[b]:32s}" + " ".join(f"{q}%: {v.ret.quantile(q / 100):+.0%}" for q in (5, 25, 50, 75, 95)) + f" | loses {(v.ret < 0).mean():.0%}, loses 20%+ {(v.ret <= -.2).mean():.0%} | fall middle {v.low.median():.0%}, 1 in 10 {v.low.quantile(.1):.0%}, 1 in 20 {v.low.quantile(.05):.0%}, worst {v.low.min():.0%} ({v.loc[v.low.idxmin(), 'k']})")
    S = {"1 Steady rise: S&P up 10%+, no fall over 10%": (W.SPY >= .10) & (L.SPY > -.10), "2 Rise with a 10%+ fall on the way": (W.SPY >= .10) & (L.SPY <= -.10), "3 Going nowhere: S&P between -10% and +10%, no 20% fall": W.SPY.between(-.10, .10, inclusive="neither") & (L.SPY > -.20), "4 Bear market: 20%+ fall or down 10%+": (W.SPY < .10) & ((L.SPY <= -.20) | (W.SPY <= -.10))}
    S["also: tech behind the S&P by 10+ points"] = W.QQQ - W.SPY <= -.10; S["also: long Treasuries down 10%+"] = W.TLT <= -.10; print("\nScenarios: share of stretches, then the middle result by portfolio, from the January position | from 100% QLD")
    for s, f in S.items():
        ks = W.index[f]; print(f"  {s:58s} {len(ks) / len(W):4.0%} (n={len(ks)})  " + " || ".join("  ".join(f"{b} {D[(D.u == u) & (D.b == b) & D.k.isin(ks)].ret.median():+.0%} (fall {D[(D.u == u) & (D.b == b) & D.k.isin(ks)].low.median():.0%})" for b in B) for u in (0, 1)))
    print("starts in 4:", list(W.index[S["4 Bear market: 20%+ fall or down 10%+"]]))


if __name__ == "__main__":
    w = sys.argv[1]
    if w == "shocks": shocks()
    elif w == "crashes": cr.CRASH = {k: (a, str((pd.Timestamp(a) + pd.Timedelta(days=372)).date())) for k, a in PEAKS.items()}; run([(k, l, u) for u in (0, 1) for k in PEAKS for l in cr.LAGS], sys.argv[2])
    elif w == "sweep": M = pd.date_range("1987-01-31", "2025-11-30", freq="3ME"); cr.CRASH = {str(m.date())[:7]: (str((m - pd.offsets.BDay(0) if m.dayofweek < 5 else m - pd.offsets.BDay(1)).date()), str((m + pd.Timedelta(days=372)).date())) for m in M}; run([(k, 0, u) for u in (0, 1) for k in cr.CRASH], sys.argv[2])
    else: report(*sys.argv[2:4])
