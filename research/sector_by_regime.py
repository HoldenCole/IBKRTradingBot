"""Entry 151: which sector was best in each regime? Descriptive, both eras.

Fidelity Select sector funds (dividends included), one source across both eras, against the Nasdaq-100 and the S&P 500 fund.

    python3 -m research.sector_by_regime
"""
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from research import half_guard as h
from research.swing.data import fetch_ohlc

F = {"Tech": "FSPTX", "Chips": "FSELX", "Software": "FSCSX", "Health care": "FSPHX", "Biotech": "FBIOX", "Financials": "FIDSX", "Banks": "FSRBX", "Energy": "FSENX", "Utilities": "FSUTX",
     "Staples": "FDFAX", "Retail": "FSRPX", "Industrials": "FCYIX", "Defense": "FSDAX", "Materials": "FSDPX", "Discretionary": "FSCPX", "Telecom": "FSTCX", "Gold miners": "FSAGX", "Nasdaq-100": "^NDX", "S&P 500": "VFINX"}


def get(kv):
    try:
        return kv[0], fetch_ohlc(kv[1], "1985-01-01")["close"]
    except Exception as e:
        return kv[0], str(e)[:80]


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as p:
        R = dict(p.map(get, F.items()))
    print("failed", {k: v for k, v in R.items() if isinstance(v, str)})
    d = pd.DataFrame({k: v for k, v in R.items() if not isinstance(v, str)})
    m = d.resample("ME").last().pct_change(fill_method=None); m.index = m.index.to_period("M"); E = h.load()
    ann = lambda z: ((1 + z).prod() ** (12 / len(z)) - 1) * 100
    P = {"1987-1996": ("1987-2006", "1987", "1996"), "1997-1999": ("1987-2006", "1997", "1999"), "2000-2006": ("1987-2006", "2000", "2006"), "2007-2016": ("2007-2026", "2007", "2016"), "2017-2026": ("2007-2026", "2017", "2026"), "1987-2006": ("1987-2006", "1987", "2006"), "2007-2026": ("2007-2026", "2007", "2026")}
    Q = {}
    for n in ("1987-2006", "2007-2026"):
        q = pd.Series({(s + pd.offsets.MonthEnd(1)).to_period("M"): a[0] for s, a in E["AGG", n]["act"].items()}); Q[n] = q[~q.index.duplicated()]
    for g in "GRSD":
        out, nn = {}, {}
        for k, (n, a, b) in P.items():
            q = Q[n]; ix = q.index[(q == g) & (q.index >= a) & (q.index <= pd.Period(b + "-12"))].intersection(m.index); x = m.loc[ix]; nn[k] = len(ix)
            if len(ix): out[k] = x.apply(lambda c: ann(c) if c.notna().all() else float("nan"))
        t = pd.DataFrame(out).round(0); print(f"\n{g}  months {nn}\n" + t.sort_values("2007-2026", ascending=False).to_string())
        if g == "G":
            for n in Q:
                k = P[n]; ix = Q[n].index[Q[n] == "G"].intersection(m.index); x = m.loc[ix]; a = x.drop(columns=["Nasdaq-100", "S&P 500"]).dropna(axis=1)
                print(n, "Growth: months the Nasdaq-100 beat the S&P", f"{(x['Nasdaq-100'] > x['S&P 500']).mean():.0%}", "| worst month", x.min().mul(100).round(0).to_dict(), "| average of all sectors", round(ann(a.mean(axis=1)), 1))
    for a, b in (("1987", "2006"), ("2000", "2012"), ("2007", "2026")):
        x = m.loc[a:b]; print(f"\nheld all the time {a}-{b}", x.apply(lambda c: ann(c) if c.notna().all() else float("nan")).round(1).sort_values(ascending=False).to_dict())
