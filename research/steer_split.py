"""Entry 164: quadrant balances steering the share of AGG against MOD (PREREGISTRATION_164.md).

    python3 -m research.steer_split <weights file from research.after_tax_days>
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import timing as t
from research.after_tax_days import KS, N
from research.scenario_odds import ERAS, closes, table
from research.sell_triggers import COST, stats
from src.portfolio.trend_cycle import cycle, quadrants, trend

RULES = {"O1": "bear odds", "O2": "rise odds", "O3": "rise minus bear", "O4": "codes rising", "O5": "readings above zero", "C": "control: 200-day"}; Q = ("CAGR", "maxDD", "Sortino")


def shares(k, e):
    """AGG share by decision day, k sessions from the month end, with odds from the periods other than e."""
    a, b = ERAS[e]; tr = D[(D.y >= 0) & ((D.date < f"{int(a) - 1}-01-01") | (D.date > f"{int(b) + 1}-01-01"))]; base = np.bincount(tr.y, minlength=4) / len(tr)
    odds = lambda g: (np.bincount(g.y, minlength=4) + 12 * base) / (len(g) + 12); pair = {q: odds(g) for q, g in tr.groupby("Y4") if len(g) >= 30}; up = {q: odds(g) for q, g in tr.groupby("Y3")}
    p = c.index.to_period("M"); last = np.flatnonzero(p[1:] != p[:-1]) + k; last = last[(last >= 0) & (last < len(c))]; m = c.iloc[last]; x, y = quadrants(cycle(m)), quadrants(trend(m)); sma = c.rolling(200).mean().iloc[last]; out = {}
    for d in m.index:
        if np.isnan(x[d]) or np.isnan(y[d]): continue
        u, v = int(x[d]), int(y[d]); o = pair.get(f"{u}{v}", up[(u in (2, 3)) + (v in (2, 3))]); rise, bear = o[0] + o[1] - base[0] - base[1], o[3] - base[3]; f = lambda z: float(np.clip(.5 + .5 * z, 0, 1)); out[d] = dict(O1=f(-bear / .1), O2=f(rise / .1), O3=f((rise - bear) / .2), O4=((u in (1, 2)) + (v in (1, 2))) / 2, O5=((u in (2, 3)) + (v in (2, 3))) / 2, C=float(m[d] >= sma[d]))
    return pd.DataFrame(out).T


def run(A, M, R, s):
    a = s.values[:, None]; W = a * A + (1 - a) * M; return (W * R).sum(1) - COST * np.abs(np.diff(W, axis=0, prepend=W[:1])).sum(1)


def job(z):
    n, k = z; e = 2 if n == N[0] else 3; R = X["R"][n]; end = pd.Timestamp("2006-12-31") if n == N[0] else R.index[-1]; A, M = (X["W"][n, k][p].fillna(0.0).loc[X["first"][n]:end] for p in ("AGG", "MOD")); r = R.loc[A.index, A.columns].values; idx = A.index; S = shares(k, e); S = S.reindex(idx.union(S.index)).ffill().shift(1).reindex(idx); out = {}
    g = lambda s: stats(pd.Series(run(A.values, M.values, r, s), index=idx))
    for v in RULES: s = S[v]; m = s.mean(); o, f = g(s), g(pd.Series(m, index=idx)); out[v] = (m, [o[q] for q in Q], [f[q] for q in Q], (s.diff().abs() > .01).sum() / (len(idx) / 252))
    for v, m in (("half and half", .5), ("100% AGG", 1.0), ("100% MOD", 0.0)): o = g(pd.Series(m, index=idx)); out[v] = [o[q] for q in Q]
    if k == 0:      # circular shifts by whole months
        mo = pd.factorize(idx.to_period("M"))[0]; first = np.r_[0, np.flatnonzero(np.diff(mo)) + 1]; rng = np.random.default_rng(164); sh = rng.integers(6, len(first) - 6, 500)
        for v in RULES: q = S[v].values[np.minimum(first + 3, len(idx) - 1)]; fx = out[v][2][0]; out[v, "luck"] = np.array([g(pd.Series(np.roll(q, z)[mo], index=idx))["CAGR"] - fx for z in sh])
    return z, out


if __name__ == "__main__":
    X = pd.read_pickle(sys.argv[1]); c = closes(); D = table(c); D = D[D.date >= "1930"]
    with get_context("fork").Pool(4) as p: O = dict(p.imap_unordered(job, sorted([(n, k) for n in N for k in KS], key=lambda z: z[1] != 0), chunksize=1))
    av = lambda n, f: np.mean([f(O[n, k]) for k in KS], axis=0); s3 = lambda v: f"{v[0]:+.1%} / {v[1]:.0%} / {v[2]:.2f}"; gain = {v: [av(n, lambda o: o[v][1][0] - o[v][2][0]) for n in N] for v in RULES}
    for v, lab in RULES.items():
        ok = []; line = f"{v:3s}{lab:22s}"
        for i, n in enumerate(N): a, f = av(n, lambda o: np.array(o[v][1])), av(n, lambda o: np.array(o[v][2])); ok.append(a[0] > f[0] and a[2] > f[2] and a[1] > f[1] - .01); line += f" | AGG {av(n, lambda o: o[v][0]):.0%}: {s3(a)} against fixed {s3(f)}, better on {sum(O[n, k][v][1][0] > O[n, k][v][2][0] for k in KS)} of 8 days, {av(n, lambda o: o[v][3]):.1f} changes a year"
        z = np.mean([O[n, 0][v, "luck"] for n in N], axis=0); me = np.mean([O[n, 0][v][1][0] - O[n, 0][v][2][0] for n in N]); luck = (z < me).mean(); print(line, f"| month-end gain {me:+.2%}, beats {luck:.0%} of shifts", "" if v == "C" else "PASS" if all(ok) and luck > .95 and np.mean(gain[v]) > np.mean(gain["C"]) else "no")
    for v in ("100% AGG", "half and half", "100% MOD"): print(f"{v:25s}", " | ".join(s3(av(n, lambda o: np.array(o[v]))) for n in N))
    s = shares(0, 3); print("share now, on the state of 23 December:", {v: round(float(s[v].iloc[-1]), 2) for v in RULES}, s.index[-1].date()); m = c.iloc[np.r_[np.flatnonzero(c.index.to_period('M')[1:] != c.index.to_period('M')[:-1]), len(c) - 1]]; print("codes now", int(quadrants(cycle(m)).iloc[-1]), int(quadrants(trend(m)).iloc[-1]))
