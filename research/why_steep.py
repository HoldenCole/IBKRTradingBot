"""Where AGG's return comes from: strip the pieces out one at a time (user question, descriptive).

    python3 -m research.why_steep <file to save the paths>
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import half_guard as h, nasdaq_guard as ng, timing as t
from research.sell_triggers import stats

N = t.N


def job(n):
    name = {"NDX2": "QLD", "NDX": "QQQ", "VUSTX": "TLT", "VUSTX3": "TMF", "CASH": "SHY", "CEF": "GLD", "FSAGX": "GDX", "FSENX2": "ERX", "FSENX": "XLE", "GSCI": "DBC", "SH_EN": "ERY", "SH_CO": "SCO"} if n == N[0] else {}
    W = t.weights((n, 0, "P1", "half"))[1]["AGG"].rename(columns=name); e = t.ERA["AGG", n]; R = e["rets"].fillna(0.0).rename(columns=name); spx = R["VFINX" if n == N[0] else "SPY"]; rf = e["rf"].reindex(R.index).ffill().fillna(0); rf = rf / 252 if rf.mean() > .003 else rf
    if len(sys.argv) > 2: print(n, list(R.columns), "bill rate a year", round(rf.mean() * 252, 3))
    out = {"AGG": t.ret(W, R)}; swap = lambda **k: t.ret(W, R.assign(**k)); two = 2 * spx - rf - .0095 / 252
    out["2x S&P 500 instead of 2x Nasdaq"] = swap(QLD=two, QQQ=spx); out["Nasdaq without borrowing"] = swap(QLD=R.QQQ); out["S&P 500 without borrowing"] = swap(QLD=spx, QQQ=spx)
    out["no other funds, cash instead"] = t.ret(W[["QLD", "QQQ"]], R[["QLD", "QQQ"]]) + (1 - W[["QLD", "QQQ"]].sum(axis=1)) * rf.reindex(W.index)
    for c, x in (("S&P 500 held", spx), ("Nasdaq held", R.QQQ), ("2x Nasdaq held", R.QLD), ("2x S&P 500 held", two)): out[c] = x.loc[W.index]
    D = pd.DataFrame(out).loc[slice(None, "2006-12-31") if n == N[0] else slice("2007-01-01", None)]; w = W.loc[D.index]; c = np.log1p(D["AGG"]); q = w["QLD"]
    grp = {"QLD": ["QLD"], "QQQ": ["QQQ"], "bonds": [x for x in ("TLT", "TMF", "IEF", "SHY") if x in w], "gold, energy, commodities": [x for x in ("GLD", "GDX", "ERX", "XLE", "DBC", "USO") if x in w], "shorts": [x for x in ("ERY", "SCO") if x in w]}
    left = [x for x in w if w[x].abs().sum() > .01 and not any(x in v for v in grp.values())]; assert not left, left
    share = {g: float((w[x] * R[x].loc[w.index]).sum().sum()) for g, x in grp.items()}; return n, D, share, float(q.mean()), w.abs().sum(axis=1).mean()


if __name__ == "__main__":
    t.ERA = h.load(); t.LEVEL = {"half": 2 * ng.under(t.ERA["AGG", N[0]]["c"])}
    with get_context("fork").Pool(2) as p: X = p.map(job, N)
    for n, D, share, q, g in X:
        print(f"\n{n}"); [print(f"  {c:34s}{(s := stats(D[c]))['CAGR']:+6.1%}  fall {s['maxDD']:4.0%}   $1 to {(1 + D[c]).prod():,.2f}") for c in D]; tot = sum(share.values()); print("  share of the summed daily gains:", {k: f"{v / tot:.0%}" for k, v in share.items()}, f"  average QLD weight {q:.0%}")
        y = ((1 + D).groupby(D.index.year).prod() - 1) * 100; print(y[["AGG", "Nasdaq held", "2x Nasdaq held", "S&P 500 held"]].round(0).astype(int).T.to_string()); a = 1 + y.AGG / 100; best = a.sort_values(ascending=False); print("  without its best 1, 2, 3 years:", [f"{(a.drop(best.index[:k]).prod()) ** (1 / (len(a) - k)) - 1:+.1%}" for k in (1, 2, 3)], "best", list(best.index[:3]), " years behind the S&P 500:", list(y.index[y.AGG < y["S&P 500 held"]]))
        m = D.AGG.nlargest(10); print("  ten best days", [f"{d.date()} {v:+.0%}" for d, v in m.items()])
    if len(sys.argv) > 1: pd.to_pickle({n: D for n, D, *_ in X}, sys.argv[1])
