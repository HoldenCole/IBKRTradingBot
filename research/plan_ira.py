"""The plan with the crash loan in a brokerage account (after tax) against the plan in a Roth IRA, where borrowing is not allowed and the same 1.2 times
exposure in the 200-week window comes from the funds: less cash and short Treasuries first, then 2x for 1x, 3x for 2x and 3x for 1x bonds. Descriptive.

    python3 -W ignore -m research.plan_ira <weights file from research.after_tax_days> <results from research.plan_after_tax>
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
import research.taxes as x
from research.after_tax_days import KS, N
from research.four_portfolios_chart import draw
from research.margin import spx
from research.portfolio_charts import INK
from research.scenario_odds import closes

SAFE = {N[0]: ("CASH",), N[1]: ("SHY", "BILLS")}; SWAP = {N[0]: (("NDX", "NDX2", 2), ("NDX2", "NDX3", 1.5), ("VUSTX", "VUSTX3", 3), ("FSENX", "FSENX2", 2)), N[1]: (("QQQ", "QLD", 2), ("QLD", "TQQQ", 1.5), ("TLT", "TMF", 3), ("XLE", "ERX", 2))}; ROWS = (("IRA", "Roth IRA, no loan", "#1f7ae0"), ("TAXED", "Brokerage + loan", INK))


def boost(w, n, size=1.2):
    """Weights with `size` times the exposure and no loan; returns them and the share of the extra that could not be placed."""
    w = {c: v * size for c, v in w.items() if v > 1e-12}; over = sum(w.values()) - 1
    for c in SAFE[n]: cut = min(over, w.get(c, 0)); w[c] = w.get(c, 0) - cut; over -= cut
    for a, b, k in SWAP[n]:
        if over <= 1e-12: break
        cut = min(over, w.get(a, 0) * (1 - 1 / k)); moved = cut / (1 - 1 / k); w[a] = w.get(a, 0) - moved; w[b] = w.get(b, 0) + moved / k; over -= cut
    if over > 1e-12: t = sum(w.values()); w = {c: v / t for c, v in w.items()}
    return w, max(over, 0) / (size - 1)


def job(a):
    n, k = a; R = D["R"][n]; W = {p: D["W"][n, k][p].fillna(0.0).loc[D["first"][n]:D["last"][n]] for p in ("AGG", "MOD")}; ix = W["AGG"].index; on = WIN.reindex(ix.union(WIN.index)).ffill().shift(1).reindex(ix).fillna(0); s = .5 + .5 * on; w = W["AGG"].mul(s, axis=0) + W["MOD"].mul(1 - s, axis=0); memo, rows, left = {}, [], []
    for d, f in zip(on.values, w.values):
        if d:
            key = f.tobytes()
            if key not in memo: q, m = boost(dict(zip(w.columns, f)), n); memo[key] = (np.array([q.get(c, 0.0) for c in w.columns]), m)
            rows.append(memo[key][0]); left.append(memo[key][1])
        else: rows.append(f)
    b = pd.DataFrame(rows, index=ix, columns=w.columns); assert abs(b.sum(axis=1) - w.sum(axis=1)).max() < 1e-6; sim = lambda z: x.simulate(z, R, RF[n], Y10, "main", tax=False); return a, sim(b), sim(w), float(np.mean(left))


if __name__ == "__main__":
    D = pd.read_pickle(sys.argv[1]); T = pd.read_pickle(sys.argv[2]); WIN = spx(closes()).W; RF = {n: (m.load_all()[c] / 100 / 252).ffill() for n, m, c in ((N[0], x.P, "IRX"), (N[1], x.E, "^IRX"))}; Y10 = pd.read_csv("research/cache/tnx.csv", index_col=0, parse_dates=True).iloc[:, 0] / 100
    with get_context("fork").Pool(4) as p: X = {a: v for a, *v in p.imap_unordered(job, [(n, k) for n in N for k in KS])}
    for n in N:
        old = n == N[0]; R, facts = {}, {}
        for key, z in {"TAXED": [T[n, k, "LOAN"][True] for k in KS], "IRA": [X[n, k][0] for k in KS], "IRA, plain plan": [X[n, k][1] for k in KS], "IRA with a loan (not allowed)": [T[n, k, "LOAN"][False] for k in KS]}.items():
            q = pd.Series(np.exp(np.mean([np.log(y[0].values) for y in z], axis=0)), index=z[0][0].index); R[key] = q.pct_change().fillna(q.iloc[0] - 1); e = float(np.exp(np.mean([np.log(y[1]) for y in z]))); facts[key] = (e, e ** (252 / len(q)) - 1, float(np.mean([y[2]["maxDD"] for y in z]))); print(n, f"{key:32s} {facts[key][1]:+.1%} / {facts[key][2]:.0%}  $1 -> {e:.2f}  days {min(y[2]['CAGR'] for y in z):+.1%} to {max(y[2]['CAGR'] for y in z):+.1%}")
        print("   share of the extra exposure that could not be placed", f"{np.mean([X[n, k][2] for k in KS]):.0%}"); ix = R["IRA"].index; w = WIN.reindex(ix.union(WIN.index)).ffill().shift(1).reindex(ix).astype(bool); ch = ix[w.ne(w.shift(1, fill_value=False)).values]; shade = [(a, next((b for b in ch if b > a), ix[-1])) for a in ch[::2]]; R["AGG"] = R["IRA"]
        draw(R, old, f"The plan in a brokerage account or a Roth IRA, {'1987 to 2006' if old else '2007 to now'}", "What $1 became. Shaded: the crash periods, when the plan takes 1.2 times its normal positions.", "Brokerage: 20% margin loan, federal tax at 24% / 15%. Roth IRA: no tax and no loan, the extra comes from 2x and 3x funds." + (" Stand-ins for newer funds." if old else ""), f"plan_ira_{'1987_2006' if old else '2007_2026'}.png", facts=facts, start=ix[0] - pd.Timedelta(days=1), rows=ROWS, shade=shade, ylim=(.6, 110) if old else (.6, 130))
