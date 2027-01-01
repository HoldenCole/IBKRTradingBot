"""Entry 172: margin on the plan (PREREGISTRATION_172.md).

    python3 -W ignore -m research.margin <weights file from research.after_tax_days>
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
import research.taxes as x
from research.after_tax_days import KS, N
from research.leg_in import steps
from research.scenario_odds import closes
from research.sell_triggers import COST, stats

WHEN = {"A": "always", "T1": "above the 200-day", "T2": "all trends up", "W": "200-week window", "V": "calm plan", "D1": "plan 15% down", "D2": "S&P 500 20% down", "C": "loan under 10-year"}; BUY = {"G": "gold", "B": "long Treasuries", "K": "Conservative"}; SIZES = (.25, .5)
REQ = {"NDX2": .5, "FSENX2": .5, "QLD": .5, "ERX": .5, "NDX3": .75, "VUSTX3": .75, "TQQQ": .75, "TMF": .75, "SH_EN": .6, "SH_CO": .6, "ERY": .6, "SCO": .6, "CASH": 0, "BILLS": 0}; Q = ("CAGR", "maxDD", "Sortino")


def since(on, off):
    s = np.where(on, 1.0, np.where(off, 0.0, np.nan)); return pd.Series(s).ffill().fillna(0).values


def spx(c):
    v = c.values; hi = np.maximum.accumulate(v); a = v >= c.rolling(200).mean().values; b = np.all([v >= c.rolling(n).mean().values for n in (168, 189, 210, 231, 252)], axis=0) & a
    return pd.DataFrame({"T1": a, "T2": b, "W": steps(c).W1.values, "D2": since(v <= .8 * hi, v >= hi)}, index=c.index).astype(float)


def borrow(want, r, rb, rate, req, reqb, month, tr):
    """Daily returns on equity. want: loan / equity known at each start of day (days x paths); r: the plan net of costs; rb: what the loan buys."""
    n, p = want.shape; out = np.empty((n, p)); L = np.zeros(p); B = np.zeros(p); use = np.zeros(p); old = np.zeros(p)      # L: loan, B: assets bought with it, both / equity
    for i in range(n):
        ch = month[i] | (want[i] != old); old = want[i]; c = np.where(ch, COST * np.abs(want[i] - B), 0.0); L = np.where(ch, want[i], L); B = np.where(ch, want[i], B)
        g = (1 - B + L) * r[i] + B * rb[i] - L * rate[i] - c; out[i] = g; B = B * (1 + rb[i]) / (1 + g); L = L * (1 + rate[i]) / (1 + g); use = np.maximum(use, (1 - B + L) * req[i] + B * reqb[i])
    return out, use


def job(z):
    n, k = z; R = X["R"][n]; end = pd.Timestamp("2006-12-31") if n == N[0] else R.index[-1]; W = {p: X["W"][n, k][p].fillna(0.0).loc[X["first"][n]:end] for p in ("AGG", "MOD", "VAGG", "CONS")}; ix = W["AGG"].index; cols = W["AGG"].columns; ret = R.loc[ix, cols].values; W = {p: w[cols].values for p, w in W.items()}
    at = lambda s, d=0: s.reindex(ix.union(s.index)).ffill().shift(1 + d).reindex(ix).fillna(0).values; a = (.5 + .5 * at(F["W"]))[:, None]; H = a * W["AGG"] + (1 - a) * W["MOD"]; net = lambda w: (w * ret).sum(1) - COST * np.abs(np.diff(w, axis=0, prepend=w[:1])).sum(1); f = lambda y: np.array([stats(pd.Series(y, index=ix))[q] for q in Q]); r = net(H); vol = lambda y: y.std() * 252 ** .5
    rate = RF[n].reindex(ix.union(RF[n].index)).ffill().shift(1).reindex(ix).values + .015 / 252; q = np.array([REQ.get(c, .25) for c in cols]); need = H @ q; gold, bond = ("CEF", "VUSTX") if n == N[0] else ("GLD", "TLT"); mo = pd.factorize(ix.to_period("M"))[0]; month = np.r_[True, np.diff(mo) > 0]; first = np.flatnonzero(month)
    eq = pd.Series((1 + r).cumprod(), index=ix); dd = eq / eq.cummax(); v = pd.Series(r, index=ix).rolling(60).std(); med = v.expanding(250).median(); ten = Y10.reindex(ix.union(Y10.index)).ffill().reindex(ix); cheap = pd.Series(ten.values > np.r_[rate[1:], rate[-1]] * 252, index=ix).astype(float)
    sig = {"A": pd.Series(1.0, index=ix), "T1": F.T1, "T2": F.T2, "W": F.W, "D1": pd.Series(since(dd.values <= .85, dd.values >= 1), index=ix), "D2": F.D2, "C": cheap}
    mixes = [net((1 - m) * H + m * W["VAGG"]) for m in np.linspace(0, 1, 11)]; vs = np.array([vol(y) for y in mixes]); fs = np.array([f(y) for y in mixes]); out = {"base": (f(r), vol(r), need.max()), "VAGG": (fs[-1], vs[-1]), "rate": rate.mean() * 252}
    rng = np.random.default_rng(172); sh = rng.integers(6, len(first) - 6, 500)
    for s in SIZES:
        for name in (*WHEN, *BUY):
            rb, qb = {"G": (R[gold].loc[ix].values, np.full(len(ix), .25)), "B": (R[bond].loc[ix].values, np.full(len(ix), .25)), "K": (net(W["CONS"]), W["CONS"] @ q)}.get(name, (r, need)); w = (lambda d: at((med / v - 1).clip(0, s).fillna(0), d)) if name == "V" else (lambda d: s * at(sig.get(name, sig["A"]), d))
            y = w(0); P = [y, np.full(len(ix), y.mean()), w(1)] 
            if k == 0 and name in WHEN and name != "A": b = y[np.minimum(first + 3, len(ix) - 1)]; P += [np.roll(b, j)[mo] for j in sh]
            o, use = borrow(np.array(P).T, r, rb, rate, need, qb, month, None); me, fx, late = f(o[:, 0]), f(o[:, 1]), f(o[:, 2]); alt = np.array([np.interp(vol(o[:, 0]), vs, fs[:, j]) for j in range(3)]); d = {"me": me, "fixed": fx, "late": late, "alt": alt, "over": vol(o[:, 0]) > vs[-1], "use": use[0], "avg": y.mean(), "y": pd.Series(o[:, 0], index=ix)}
            if len(P) > 3: yrs = len(ix) / 252; g = (1 + o[:, 3:]).prod(0) ** (1 / yrs) - 1; d["luck"] = g - fx[0]
            out[name, s] = d
    out["r"] = pd.Series(r, index=ix); return z, out


if __name__ == "__main__":
    X = pd.read_pickle(sys.argv[1]); c = closes(); F = spx(c); RF = {n: (m.load_all()[i] / 100 / 252).ffill().dropna() for n, m, i in ((N[0], x.P, "IRX"), (N[1], x.E, "^IRX"))}; Y10 = pd.read_csv("research/cache/tnx.csv", index_col=0, parse_dates=True).iloc[:, 0].dropna() / 100
    with get_context("fork").Pool(4) as p: O = dict(p.imap_unordered(job, sorted([(n, k) for n in N for k in KS], key=lambda z: z[1] != 0), chunksize=1))
    if len(sys.argv) > 2: pd.to_pickle(O, sys.argv[2])
    av = lambda n, g: np.mean([g(O[n, k]) for k in KS], axis=0); f3 = lambda v: f"{v[0]:+.1%} / {v[1]:.0%} / {v[2]:.2f}"; base = [av(n, lambda o: o["base"][0]) for n in N]
    print("return / worst fall / Sortino, 1987-2006 | 2007-2026; average of eight decision days\nplan".ljust(30), " | ".join(map(f3, base)), " loan rate", [f"{av(n, lambda o: o['rate']):.1%}" for n in N], " margin needed at most", [f"{max(O[n, k]['base'][2] for k in KS):.0%}" for n in N]); print("Very Aggressive, no loan".ljust(30), " | ".join(f3(av(n, lambda o: o["VAGG"][0])) for n in N))
    for s in SIZES:
        print(f"\nloan {s:.0%} of equity")
        for v, lab in {**WHEN, **BUY}.items():
            g = lambda key: [av(n, lambda o: o[v, s][key]) for n in N]; me, fx, late, alt, avg = map(g, ("me", "fixed", "late", "alt", "avg")); use = [max(O[n, k][v, s]["use"] for k in KS) for n in N]; ok = [all(a[0] >= b[0] + .01 and a[2] >= b[2] and a[1] >= b[1] - .03 for a, b in zip(me, base))]; txt = ""
            if v in WHEN and v != "A": luck = float((np.mean([O[n, 0][v, s]["luck"] for n in N], axis=0) < np.mean([O[n, 0][v, s]["me"][0] - O[n, 0][v, s]["fixed"][0] for n in N])).mean()); ok.append(all(a[0] > b[0] and a[2] > b[2] for a, b in zip(me, fx)) and luck > .95); txt = f"; constant {f3(fx[0])} | {f3(fx[1])}, beats {luck:.0%} of shifts"
            ok += [all(a[0] > b[0] for a, b in zip(me, alt)), max(use) < 1]
            print(f"{v:2s} {lab:20s} avg {avg[0]:.0%}/{avg[1]:.0%}  {f3(me[0])} | {f3(me[1])}{txt}; same volatility without a loan {f3(alt[0])} | {f3(alt[1])}; margin used at worst {use[0]:.0%}/{use[1]:.0%}; late {f3(late[0])} | {f3(late[1])}  {ok} {'PASS' if all(ok) else 'no'}")
