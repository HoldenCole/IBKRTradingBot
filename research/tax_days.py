"""Entries 157 and 158 together — after-tax results when the month is decided on other days.

    python3 -m research.tax_days <weights file saved by research.timing>
"""
import sys
import numpy as np, pandas as pd
import research.taxes as t

if __name__ == "__main__":
    D = pd.read_pickle(sys.argv[1]); y = pd.read_csv("research/cache/tnx.csv", index_col=0, parse_dates=True).iloc[:, 0] / 100; KS = (-4, -3, -2, -1, 0, 5, 10, 15)
    for x in ("AGG", "MOD", "VAGG"):
        for n, m, c in ((t.N[0], t.P, "IRX"), (t.N[1], t.E, "^IRX")):
            rf = (m.load_all()[c] / 100 / 252).ffill(); q = {k: [t.simulate(D["X"][n, k, "P1", 1][x], D["R"][n], rf, y, "main", tax=z)[2] for z in (False, True)] for k in KS}
            print(x, n, "kept after tax by day:", " ".join(f"{k:+d} {v[1]['CAGR']:.1%}" for k, v in q.items()), f"| average of the other 7: before tax {np.mean([v[0]['CAGR'] for k, v in q.items() if k]):.1%}, after {np.mean([v[1]['CAGR'] for k, v in q.items() if k]):.1%}, worst fall {np.mean([v[1]['maxDD'] for k, v in q.items() if k]):.0%}")
