"""The four-portfolio charts after tax, averaged over eight trading days. python3 -m research.after_tax_chart <file from research.after_tax_days>"""
import sys

import numpy as np, pandas as pd
from research.after_tax_days import KS, N
from research.four_portfolios_chart import ROWS, draw

if __name__ == "__main__":
    X = pd.read_pickle(sys.argv[1])
    for n in N:
        old = n == N[0]; R, facts = {}, {}
        for p, *_ in ROWS:
            v = [X[n, k, p][True] for k in KS if (n, k, p) in X]; q = np.exp(np.mean([np.log(z[0].values) for z in v], axis=0)); q = pd.Series(q, index=v[0][0].index)      # the typical account: geometric average of the eight
            R[p] = q.pct_change().fillna(q.iloc[0] - 1); e = float(np.exp(np.mean([np.log(z[1]) for z in v]))); facts[p] = (e, e ** (252 / len(q)) - 1, float(np.mean([z[2]["maxDD"] for z in v])))
        start = R["AGG"].index[0] - pd.Timedelta(days=1); print(n, start.date(), R["AGG"].index[-1].date())
        draw(R, old, "What you keep after tax: $1 from early 1987 to the end of 2006" if old else "What you keep after tax: $1 invested in early 2007", "Current rules, on an average trading day instead of the last day of the month",
             "Average of eight trading days. Federal tax at 24% (15% on gains held over a year), paid every April, and on everything at the end." + (" Stand-ins for newer funds." if old else ""), "after_tax_1987_2006.png" if old else "after_tax.png", facts, start)
