"""All four portfolios if the S&P 500 falls to its 200-week average: five past falls replayed from January 2027's holdings. Descriptive.

    python3 -W ignore -m research.scenarios_200week [file to save]
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import crash_replay as cr, timing as t
from research.nasdaq_guard import under
from research.way_down import FALLS

T = ("CONS", "MOD", "HALF", "AGG", "VAGG"); NAME = {"1990": "1990 oil shock, recession", "2000-01": "2000-01 tech bust", "2007-08": "2007-08 credit crisis", "2020": "2020 Covid", "2022": "2022 inflation"}


def job(a):
    k, lag, u = a; q = cr.play(a)[1]; h = cr.history(k, cr.NOW)[0]; r = {x: q["now", x].values for x in cr.TIERS}; r["SPY"] = h["SPY"].fillna(0).values; n = min(map(len, r.values())); return a, pd.DataFrame({x: v[:n] for x, v in r.items()}, index=h.index[:n])


if __name__ == "__main__":
    t.GUARDED = {**t.GUARDED, "AGG": .5, "CONS": 1.0}; cr.TIERS = ("CONS", "MOD", "AGG", "VAGG"); cr.CRASH = {k: (a, str((pd.Timestamp(b) + pd.Timedelta(days=372)).date())) for k, (a, b) in FALLS.items()}; cr.ready(); cr.VERSIONS = {"now": lambda c, z: under(c)}
    with get_context("fork").Pool(4) as p: X = dict(p.imap_unordered(job, [(k, l, u) for u in (0, 1) for k in FALLS for l in cr.LAGS], chunksize=1))
    if len(sys.argv) > 1: pd.to_pickle(X, sys.argv[1])
    grow = lambda r, x: (1 + r[x]).cumprod() if x != "HALF" else .5 * (1 + r.AGG).cumprod() + .5 * (1 + r.MOD).cumprod(); low = lambda q: (q / q.cummax().clip(lower=1) - 1).min()
    for u in (0, 1):
        print(f"\nstart: {'100% Growth books, after a 12% rally' if u else 'January 2027 holdings, 60% Growth 40% Deflation'}; average of four start dates"); print(f"{'':30s}{'S&P':>6s} | " + "".join(f"{x:>16s}" for x in T) + "    to the line (worst fall on the way) then the year after")
        for k, (a, b) in FALLS.items():
            v = {x: [(lambda q: (q.asof(pd.Timestamp(b)) - 1, low(q.loc[:b]), q.iloc[-1] / q.asof(pd.Timestamp(b)) - 1, low(q)))(grow(X[k, l, u], x)) for l in cr.LAGS] for x in (*T, "SPY")}; m = {x: np.mean(z, axis=0) for x, z in v.items()}
            print(f"{NAME[k]:30s}{m['SPY'][0]:>+6.0%} | " + "".join(f"{m[x][0]:>+7.0%} ({m[x][1]:>4.0%})  " for x in T)); print(f"{'   the year after':30s}{m['SPY'][2]:>+6.0%} | " + "".join(f"{m[x][2]:>+7.0%}         " for x in T))
