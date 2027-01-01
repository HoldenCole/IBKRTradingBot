"""The four portfolios on the way to the S&P 500's 200-week average and in the year after (descriptive).

    python3 -W ignore -m research.long_average_portfolios <weights file from research.after_tax_days> <file from research.long_average>
"""
import sys

import numpy as np, pandas as pd
from research.after_tax_days import KS, N
from research.sell_triggers import COST

if __name__ == "__main__":
    X, Y = pd.read_pickle(sys.argv[1]), pd.read_pickle(sys.argv[2]); c = Y["c"]; T = ("CONS", "MOD", "AGG", "VAGG"); eq = {}
    for n in N:
        R = X["R"][n]; end = pd.Timestamp("2006-12-31") if n == N[0] else R.index[-1]
        for t in T:
            r = []
            for k in KS: w = X["W"][n, k][t].fillna(0.0).loc[X["first"][n]:end]; r.append((w * R.loc[w.index, w.columns]).sum(axis=1) - COST * w.diff().abs().sum(axis=1).fillna(0))
            eq[n, t] = (1 + pd.concat(r, axis=1)).cumprod()
    sp = lambda a, b: c.asof(pd.Timestamp(b)) / c.asof(pd.Timestamp(a)) - 1
    print(f"{'':58s}" + "".join(f"{t:>7s}" for t in ("S&P", "MOD", "HALF", "AGG", "VAGG")))
    for lab, a, b in (("1990 high to the line", "1990-07-16", "1990-10-10"), ("the year after", "1990-10-10", "1991-10-09"), ("2000 high to the line", "2000-03-24", "2001-03-12"), ("line to the low", "2001-03-12", "2002-10-09"), ("2007 high to the line", "2007-10-09", "2008-03-07"), ("line to the low", "2008-03-07", "2009-03-09"), ("2020 high to the line", "2020-02-19", "2020-03-12"), ("the year after", "2020-03-12", "2021-03-12"), ("2022 high to the line", "2022-01-03", "2022-09-30"), ("the year after", "2022-09-30", "2023-09-29")):
        n = N[0] if a < "2007" else N[1]; f = {t: (eq[n, t].asof(pd.Timestamp(b)) / eq[n, t].asof(pd.Timestamp(a)) - 1).mean() for t in T}; f["HALF"] = (f["AGG"] + f["MOD"]) / 2; print(f"{lab:32s}{a} to {b}  " + "".join(f"{x:>+7.0%}" for x in (sp(a, b), f["MOD"], f["HALF"], f["AGG"], f["VAGG"])))
