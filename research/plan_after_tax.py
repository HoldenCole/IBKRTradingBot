"""The agreed plan after tax, with the 20% loan in the 200-week window (entry 172), average of eight decision days. Lot-level tax from entry 157.

    python3 -W ignore -m research.plan_after_tax <weights file from research.after_tax_days> <out>      # add "chart" to draw from <out>
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
import research.taxes as x
from research.after_tax_days import KS, N
from research.margin import spx
from research.portfolio_charts import INK
from research.scenario_odds import closes

V = ("LOAN", "PLAN", "AGG", "SPX"); ROWS = (("PLAN", "Plan + crash loan", INK), ("NOLOAN", "Plan, no loan", "#1f7ae0"), ("AGG", "100% Aggressive", "#e08a00"), ("SPX", "S&P 500", "#9a9a9a"))


def job(a):
    n, k, v = a; R = D["R"][n]; W = {p: D["W"][n, k][p].fillna(0.0).loc[D["first"][n]:D["last"][n]] for p in ("AGG", "MOD")}; ix = W["AGG"].index; on = WIN.reindex(ix.union(WIN.index)).ffill().shift(1).reindex(ix).fillna(0); s = .5 + .5 * on
    w = {"AGG": W["AGG"], "SPX": pd.DataFrame(0.0, index=ix, columns=R.columns).assign(**{"VFINX" if n == N[0] else "SPY": 1.0})}.get(v, W["AGG"].mul(s, axis=0) + W["MOD"].mul(1 - s, axis=0)); return a, {t: x.simulate(w, R, RF[n], Y10, "main", tax=t, loan=.2 * on.values if v == "LOAN" else None) for t in (True, False)}


if __name__ == "__main__":
    if sys.argv[-1] != "chart":
        D = pd.read_pickle(sys.argv[1]); WIN = spx(closes()).W; RF = {n: (m.load_all()[c] / 100 / 252).ffill() for n, m, c in ((N[0], x.P, "IRX"), (N[1], x.E, "^IRX"))}; Y10 = pd.read_csv("research/cache/tnx.csv", index_col=0, parse_dates=True).iloc[:, 0] / 100
        with get_context("fork").Pool(4) as p: X = dict(p.imap_unordered(job, [(n, k, v) for n in N for v in V for k in KS if v != "SPX" or k == 0], chunksize=1))
        pd.to_pickle(X, sys.argv[2])
    X = pd.read_pickle(sys.argv[2]); from research.four_portfolios_chart import draw
    for n in N:
        old = n == N[0]; R, facts = {}, {}
        for v, key in zip(V, ("PLAN", "NOLOAN", "AGG", "SPX")):
            z = [X[n, k, v] for k in KS if (n, k, v) in X]; f = lambda t, m: np.mean([q[t][2][m] for q in z]); eq = z[0][True][0]; q = pd.Series(np.exp(np.mean([np.log(y[True][0].values) for y in z], axis=0)), index=eq.index); R[key] = q.pct_change().fillna(q.iloc[0] - 1); e = float(np.exp(np.mean([np.log(y[True][1]) for y in z]))); facts[key] = (e, e ** (252 / len(q)) - 1, f(True, "maxDD"))
            print(n, f"{key:7s} after tax {f(True, 'CAGR'):+.1%} fall {f(True, 'maxDD'):.0%}  before tax {f(False, 'CAGR'):+.1%} fall {f(False, 'maxDD'):.0%}  $1 -> {e:.2f} after tax, {np.exp(np.mean([np.log(y[False][1]) for y in z])):.2f} before; days {min(y[True][2]['CAGR'] for y in z):+.1%} to {max(y[True][2]['CAGR'] for y in z):+.1%}; trading days a year {f(True, 'trades'):.0f}")
        yr = pd.DataFrame({k: ((1 + r).groupby(r.index.year).prod() - 1) * 100 for k, r in R.items()}).round(0).astype(int); print(yr.T.to_string()); print("losing years", (yr < 0).sum().to_dict())
        if sys.argv[-1] == "chart":
            ix = R["PLAN"].index; w = spx(closes()).W; w = w.reindex(ix.union(w.index)).ffill().shift(1).reindex(ix).astype(bool); ch = ix[w.ne(w.shift(1, fill_value=False)).values]; shade = [(a, next((b for b in ch if b > a), ix[-1])) for a in ch[::2]]
            draw(R, old, f"Your plan after tax, {'1987 to 2006' if old else '2007 to now'}", "What $1 became after tax. The plan borrows 20% of the account only in the shaded periods, after interest.", "Shaded: after the S&P 500 fell to its 200-week average. Federal tax at 24% (15% on gains held over a year), and on everything at the end." + (" Stand-ins for newer funds." if old else ""), f"plan_after_tax_{'1987_2006' if old else '2007_2026'}.png", facts=facts, start=ix[0] - pd.Timedelta(days=1), rows=ROWS, shade=shade, ylim=(.42, 60) if old else (.4, 70))
