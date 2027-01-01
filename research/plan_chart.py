"""Wide charts: the agreed 2027 plan (half AGG half MOD, all AGG at the 200-week average, entry 168) against the four portfolios.

    python3 -W ignore -m research.plan_chart <weights file from research.after_tax_days>
"""
import sys

import numpy as np, pandas as pd
from research.after_tax_days import KS, N
from research.four_portfolios_chart import ROWS, draw
from research.portfolio_charts import INK
from research.scenario_odds import closes
from research.sell_triggers import stats
from research.way_down import AGG, CONS, HALF, MOD, VAGG, T, state, total

BOOK = {"CONS": CONS, "MOD": MOD, "AGG": AGG, "VAGG": VAGG, "half and half": HALF}; rows = (ROWS[0], ROWS[1], ("PLAN", "The plan", INK), *ROWS[2:])
if __name__ == "__main__":
    X = pd.read_pickle(sys.argv[1]); WIN = state(closes())[0]
    for n in N:
        old = n == N[0]; R = X["R"][n]; end = pd.Timestamp("2006-12-31") if old else R.index[-1]; P = {}
        for k in KS:
            F = [X["W"][n, k][p].fillna(0.0).loc[X["first"][n]:end] for p in T]; ix, col = F[2].index, F[2].columns; r = R.loc[ix, col].values; W = np.stack([f.reindex(columns=col).fillna(0).values for f in F], 1); w = WIN.reindex(ix.union(WIN.index)).ffill().shift(1).reindex(ix).astype(bool)
            for t, b in BOOK.items(): P.setdefault(t, []).append(pd.Series(total(np.broadcast_to(b, (len(ix), 4)), W, r), index=ix))
            P.setdefault("PLAN", []).append(pd.Series(total(np.where(w.values[:, None], AGG, HALF), W, r), index=ix))
        P["SPX"] = [R["VFINX" if old else "SPY"].reindex(ix).fillna(0.0)]; Y = {t: np.expm1(np.mean([np.log1p(x) for x in v], axis=0)) for t, v in P.items()}; Y = {t: pd.Series(v, index=ix) for t, v in Y.items()}
        facts = {t: ((1 + Y[t]).prod(), *np.mean([[stats(x)[q] for q in ("CAGR", "maxDD")] for x in P[t]], axis=0)) for t in P}; ch = ix[w.ne(w.shift(1, fill_value=False)).values]; shade = [(a, next((b for b in ch if b > a), ix[-1])) for a in ch[::2]]
        print(n, ix[0].date(), ix[-1].date(), [(a.date(), b.date()) for a, b in shade], "half and half", [round(float(v), 3) for v in facts["half and half"]])
        draw(Y, old, f"The plan against the four portfolios, {'1987 to 2006' if old else '2007 to now'}", "What $1 became. The plan is half Aggressive, half Moderate, and 100% Aggressive in the shaded periods.", f"Shaded: after the S&P 500 fell to its 200-week average. {'Stand-ins for ETFs that did not exist yet. ' if old else f'To {ix[-1]:%-d %B %Y}. '}Past prices replayed, after costs, before tax.", f"plan_{'1987_2006' if old else '2007_2026'}.png", facts=facts, start=ix[0], rows=rows, shade=shade, ylim=(.42, 330) if old else (.4, 420))
        y = pd.DataFrame({t: (1 + v).cumprod() for t, v in Y.items()}); print("plan behind the S&P last", (y.PLAN < y.SPX)[lambda x: x].index[-1].date()); print(pd.DataFrame({t: ((1 + v).groupby(ix.year).prod() - 1) * 100 for t, v in Y.items()}).round(0).astype(int).loc[[1987, 1990, 2000, 2001, 2002] if old else [2008, 2020, 2022, 2025, 2026]].to_string())
