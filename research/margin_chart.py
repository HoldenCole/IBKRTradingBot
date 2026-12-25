"""Entry 172 wide charts: the plan with and without a loan of 25% of the account.

    python3 -W ignore -m research.margin_chart <weights file> <series.pkl from research.margin_checks>
"""
import sys

import numpy as np, pandas as pd
from research.after_tax_days import KS, N
from research.four_portfolios_chart import draw
from research.portfolio_charts import INK
from research.sell_triggers import stats
from research.way_down import state
from research.scenario_odds import closes

ROWS = (("A", "Loan always", "#d9383a"), ("W", "Loan after crash", "#1f7ae0"), ("AGG", "100% Aggressive", "#e08a00"), ("PLAN", "Plan, no loan", INK), ("SPX", "S&P 500", "#9a9a9a"))
if __name__ == "__main__":
    X, D = pd.read_pickle(sys.argv[1]), pd.read_pickle(sys.argv[2]); WIN = state(closes())[0]
    for n in N:
        old = n == N[0]; P = {"A": [D["O"][n, k]["A"] for k in KS], "W": [D["O"][n, k]["W"] for k in KS], "PLAN": [D["O"][n, k]["plan"] for k in KS], "AGG": [D["AGG"][n, k] for k in KS]}; ix = P["PLAN"][0].index; P["SPX"] = [X["R"][n]["VFINX" if old else "SPY"].reindex(ix).fillna(0.0)]
        Y = {t: pd.Series(np.expm1(np.mean([np.log1p(x.values) for x in v], axis=0)), index=ix) for t, v in P.items()}; facts = {t: ((1 + Y[t]).prod(), *np.mean([[stats(x)[q] for q in ("CAGR", "maxDD")] for x in P[t]], axis=0)) for t in P}
        w = WIN.reindex(ix.union(WIN.index)).ffill().shift(1).reindex(ix).astype(bool); ch = ix[w.ne(w.shift(1, fill_value=False)).values]; shade = [(a, next((b for b in ch if b > a), ix[-1])) for a in ch[::2]]
        draw(Y, old, f"Does margin help the plan? {'1987 to 2006' if old else '2007 to now'}", "What $1 became following the plan, with and without a loan of 25% of the account", f"Shaded: after the S&P 500 fell to its 200-week average, when the blue line borrows. {'Stand-ins for ETFs that did not exist yet. ' if old else f'To {ix[-1]:%-d %B %Y}. '}After costs, before tax.", f"margin_{'1987_2006' if old else '2007_2026'}.png", facts=facts, start=ix[0], rows=ROWS, shade=shade, ylim=(.42, 200) if old else (.4, 260))
