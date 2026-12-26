"""Entry 152, follow-up, descriptive: months the switch said growth off while ex-tech was still above its average.

    python3 -m research.tech_split_cases
"""
import pandas as pd
from research import tech_split as t
from research import half_guard as h
from research.swing.data import fetch_ohlc

if __name__ == "__main__":
    t.RSP = fetch_ohlc("RSP", "2003-01-01")["close"].pct_change(); E = h.load(); rows = []
    for n in t.N:
        e = t.prep(E["AGG", n], n); S = sorted(e["act"]); R = e["rets"].fillna(0); q = "NDX" if n == t.N[0] else "QQQ"
        for i, s in enumerate(S[:-1]):
            lab, w = e["act"][s]
            if lab in "SD" and t.look(e["ex"], s):
                x = R[(R.index > s) & (R.index <= S[i + 1])]; g = lambda r: ((1 + r).prod() - 1) * 100
                rows.append((str((s + pd.offsets.MonthEnd(1)).date())[:7], lab, "below" if not t.look(e["tech"], s) else "above", g(sum(x[a] * k for a, k in w.items())), g(x.X1), g(x.X2), g(x[q]), g(x[q + "2" if q == "NDX" else "QLD"])))
    d = pd.DataFrame(rows, columns=["month", "book", "tech is", "AGG as is", "ex-tech 1x", "ex-tech 2x", "Nasdaq 1x", "Nasdaq 2x"]); print(d.round(1).to_string(index=False)); v = d.columns[3:]
    print("\nmean", d[v].mean().round(1).to_dict(), "\nworst", d[v].min().round(1).to_dict(), "\nAGG as is beat ex-tech 2x in", int((d["AGG as is"] > d["ex-tech 2x"]).sum()), "and ex-tech 1x in", int((d["AGG as is"] > d["ex-tech 1x"]).sum()), "of", len(d)); print(d.groupby("book")[list(v)].mean().round(1).to_string())
