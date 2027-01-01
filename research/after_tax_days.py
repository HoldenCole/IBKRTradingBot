"""The four portfolios after tax, averaged over eight trading days in the month (matrix v21). Lot-level simulator from entry 157.

    python3 -m research.after_tax_days weights <file>      # then: accounts <file> <out>
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
import research.taxes as x
from research import half_guard as h, nasdaq_guard as ng, timing as t

N, KS = t.N, (-4, -3, -2, -1, 0, 5, 10, 15); T = ("CONS", "MOD", "AGG", "VAGG")


def build(a):
    n, k = a; q = t.weights((n, k, "P1", "twice"))[1]; t.T = ("CONS",); out = {"AGG": q["AGG"], "CONS": t.weights((n, k, "now", 1))[1]["CONS"]}; t.T = T[1:]; return a, out


def account(a):
    n, k, p = a; R = D["R"][n]; W = pd.DataFrame(0.0, index=D["W"][n, 0]["AGG"].index, columns=R.columns).assign(**{"VFINX" if n == N[0] else "SPY": 1.0}) if p == "SPX" else D["W"][n, k][p]
    W = W.fillna(0.0).loc[D["first"][n]:D["last"][n]]; out = {}
    for tax in (True, False): eq, end, f = x.simulate(W, R, RF[n], Y10, "main", tax=tax); out[tax] = (eq, end, f)
    return a, out


if __name__ == "__main__":
    if sys.argv[1] == "weights":
        old = pd.read_pickle(sys.argv[3]); t.ERA = h.load(); t.GUARDED = {**t.GUARDED, "CONS": 1.0}; t.LEVEL = {"twice": 2 * ng.under(t.ERA["AGG", N[0]]["c"])}
        with get_context("fork").Pool(4) as p: X = dict(p.map(build, [(n, k) for n in N for k in KS], chunksize=1))
        for a in X: X[a].update({p: old["X"][*a, "P1", 1][p] for p in ("MOD", "VAGG")})
        first = {n: max(X[n, k][p].index[0] for k in KS for p in T) for n in N}; first[N[1]] = max(first[N[1]], pd.Timestamp("2007-01-03")); R = {n: t.ERA["AGG", n]["rets"].fillna(0.0) for n in N}
        for n in N: w = X[n, 0]; print(n, "from", first[n].date(), {p: "{CAGR:+.1%} / {maxDD:.0%}".format(**t.stats(t.ret(w[p].loc[:"2006-12-31" if n == N[0] else None], R[n]))) for p in T})
        pd.to_pickle({"W": X, "R": R, "first": first, "last": {N[0]: pd.Timestamp("2006-12-31"), N[1]: None}}, sys.argv[2])
    else:
        D = pd.read_pickle(sys.argv[2]); RF = {n: (m.load_all()[c] / 100 / 252).ffill() for n, m, c in ((N[0], x.P, "IRX"), (N[1], x.E, "^IRX"))}; Y10 = pd.read_csv("research/cache/tnx.csv", index_col=0, parse_dates=True).iloc[:, 0] / 100
        with get_context("fork").Pool(4) as p: X = dict(p.imap_unordered(account, [(n, k, q) for n in N for q in T for k in KS] + [(n, 0, "SPX") for n in N], chunksize=1))
        for n in N:
            for q in ("VAGG", "AGG", "MOD", "SPX", "CONS"): v = [X[n, k, q] for k in KS if (n, k, q) in X]; f = lambda tax, m: np.mean([z[tax][2][m] for z in v]); print(n, q, f"after tax {f(True, 'CAGR'):+.1%} ({min(z[True][2]['CAGR'] for z in v):+.1%} to {max(z[True][2]['CAGR'] for z in v):+.1%}), fall {f(True, 'maxDD'):.0%}; before tax {f(False, 'CAGR'):+.1%}, fall {f(False, 'maxDD'):.0%}")
        pd.to_pickle(X, sys.argv[3])
