"""Entry 157 — what each portfolio keeps after tax, lot by lot. See PREREGISTRATION_157.md.

    python3 -m research.taxes <weights file saved by research.timing>
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research.sell_triggers import COST, E, P, stats
from src.data.yahoo import fetch_yahoo_daily_window

N = ("1987-2006", "2007-2026"); CASES = {"main": dict(o=.24, l=.15, st=0.0), "high": dict(o=.358, l=.188, st=.05)}
# kind: how gains are taxed; pay: yearly payout, a number or a rate series; inc: how the payout is taxed (q long-term rate, i income, t Treasury income, exempt from state tax)
KIND = {**dict.fromkeys(("GLD", "FKRCX", "CEF"), "gold"), **dict.fromkeys(("DBC", "SCO", "GSCI", "SH_CO"), "mark")}
PAY = {"SPY": (.018, "q"), "VFINX": (.022, "q"), "QQQ": (.007, "q"), "NDX": (.003, "q"), "XLE": (.028, "q"), "FSENX": (.015, "q"), "XLP": (.025, "q"), "FDFAX": (.015, "q"), "GDX": (.008, "q"), "FSAGX": (.008, "q"), "SHY": ("rf", "t"), "CASH": ("rf", "t"), "IEF": ("y10", "t"), "TLT": ("y10", "t"), "VUSTX": ("y10", "t"), "TMF": ("rf", "i"), "VUSTX3": ("rf", "i"), "DBC": ("rf", "i"), "FKRCX": (.005, "q")}
FUT = {"QLD": 2, "TQQQ": 3, "NDX2": 2, "NDX3": 3}; BASE = {"QLD": "QQQ", "TQQQ": "QQQ", "NDX2": "NDX", "NDX3": "NDX"}


def simulate(W, R, rf, y10, case, lots="high", skip=0.0, twin=False, fut=None, tax=True, drift=.05, daily=False, loan=None, band=(.17, .25), spread=.015):
    """Returns (daily account value after tax paid, final value after selling everything, facts). fut: None, 'same' or 'cost'.
    loan: borrowed share of the account wanted each day (entry 172), at the bill yield + spread, reset when it leaves band. Interest is not deducted."""
    r = CASES[case]; R = R.loc[W.index]; d = W.index; cols = [c for c in W if W[c].abs().max() > 1e-9]; W = W[cols]; R = R[cols].copy(); rf = rf.reindex(d).ffill().fillna(0); y10 = y10.reindex(d).ffill().bfill() / 252; kind = {c: KIND.get(c, "std") for c in cols}; pay = {}
    if fut:
        for c in cols:
            if c in FUT:
                kind[c] = "mark"; pay[c] = (rf, "i")
                if fut == "cost": k = FUT[c]; R[c] = k * (BASES[BASE[c]].reindex(d).fillna(0) - rf - .004 / 252) + rf
    TR = (1 + R).cumprod().values; one = np.ones((1, len(cols))); TR = np.vstack([one, TR]); I = {}
    for j, c in enumerate(cols):
        p, how = pay.get(c, PAY.get(c, (0.0, "q"))); s = (rf if isinstance(p, str) and p == "rf" else y10 if isinstance(p, str) else pd.Series(p / 252, index=d)) if not isinstance(p, pd.Series) else p; I[j] = (np.concatenate([[0.0], np.cumsum(TR[:-1, j] * s.values)]), how)
    lo = np.zeros(len(d)) if loan is None else np.asarray(loan, float); G = np.concatenate([[1.0], np.cumprod(1 + rf.values + spread / 252)])
    w = W.values; n = len(d); day = [d[0] - pd.Timedelta(days=1), *d]; mo = np.array([x.year * 12 + x.month for x in day]); L = {j: [] for j in range(len(cols))}      # a lot: [units, basis per unit, day bought, twin]
    use = {j: 0 for j in L}; recent = []; book = dict.fromkeys(("st", "lt", "gold", "q", "i", "t"), 0.0); carry = {"st": 0.0, "lt": 0.0}; due = 0.0; cash = 1.0; paid = traded = washed = 0.0; steps_ = []; eq = np.zeros(n + 1); last = 0; trades = 0

    def rate(j, held): return {"std": r["l"] if held else r["o"], "gold": min(.28, r["o"]) if held else r["o"], "mark": .6 * r["l"] + .4 * r["o"]}[kind[cols[j]]] + r["st"]
    def gain(j, g, held):
        k = kind[cols[j]]
        if k == "mark": book["lt"] += .6 * g; book["st"] += .4 * g
        elif not held: book["st"] += g
        else: book["gold" if k == "gold" else "lt"] += g
    def income(e):
        for j, ls in L.items():
            c, how = I[j]; x = c[e] - c[last]
            if x and ls: book[how] += x * sum(l[0] for l in ls); [l.__setitem__(1, l[1] + x) for l in ls]
    def sell(j, value, e):
        nonlocal cash, traded, washed
        px = TR[e, j]; units = value / px; ls = L[j]; age = lambda l: (day[e] - l[2]).days > 365
        key = {"high": lambda l: -l[1], "old": lambda l: l[2], "tax": lambda l: (px - l[1]) * rate(j, age(l))}[lots]; ls.sort(key=key)
        for l in list(ls):
            if units <= 1e-12: break
            x = min(units, l[0]); g = x * (px - l[1]); l[0] -= x; units -= x
            if l[0] <= 1e-12: ls.remove(l)
            if g < 0 and kind[cols[j]] != "mark":
                left = x; per = -g / x
                for m in ls:      # replacement bought in the 30 days before
                    if left > 0 and m is not l and m[0] > 1e-12 and m[3] == l[3] and 0 <= (day[e] - m[2]).days <= 30: a = min(left, m[0]); m[1] += per * a / m[0]; left -= a; washed += per * a
                gain(j, -per * left, age(l)); recent.append([j, l[3], day[e], per, left, age(l)]) if left > 0 else None
            else: gain(j, g, age(l))
        traded += value; cash += value * (1 - COST)
    def buy(j, value, e):
        nonlocal cash, traded, washed
        if twin and any(q[0] == j and q[1] == use[j] and (day[e] - q[2]).days <= 30 and q[4] > 0 for q in recent): use[j] ^= 1
        if value <= 1e-12: return
        px = TR[e, j]; u = value * (1 - COST) / px; basis = 1.0 * value / u
        left = u; add = 0.0
        for q in recent:
            if left > 0 and q[0] == j and q[1] == use[j] and q[4] > 0 and (day[e] - q[2]).days <= 30: a = min(left, q[4]); add += q[3] * a; q[4] -= a; left -= a; gain(j, q[3] * a, q[5]); washed += q[3] * a
        L[j].append([u, basis + add / u, day[e], use[j]]); traded += value; cash -= value
    def total(e): return cash + sum(sum(l[0] for l in ls) * TR[e, j] for j, ls in L.items())
    def settle():
        """Tax on the year in `book`; losses left over carry forward."""
        s, l, g = book["st"] + carry["st"], book["lt"] + carry["lt"], book["gold"]; l2 = l + g if l < 0 or g < 0 else l; g = 0.0 if l < 0 or g < 0 else g; l = l2
        if s < 0 and g > 0: a = min(-s, g); g -= a; s += a
        if s < 0 < l: a = min(-s, l); l -= a; s += a
        elif l < 0 < s: a = min(-l, s); s -= a; l += a
        t = max(s, 0) * (r["o"] + r["st"]) + max(l, 0) * (r["l"] + r["st"]) + g * (min(.28, r["o"]) + r["st"]) + book["q"] * (r["l"] + r["st"]) + book["i"] * (r["o"] + r["st"]) + book["t"] * r["o"]
        carry.update(st=min(s, 0), lt=min(l, 0)); [book.__setitem__(k, 0.0) for k in book]; return t

    interest = 0.0; at = 0
    for e in range(n):
        if cash < 0 and loan is not None: i = cash * (G[e] / G[at] - 1); interest -= i; cash += i
        at = e; V = total(e) if lo[e] else 1.0; out = lo[e] > 0 and not band[0] <= -cash / V <= band[1]; tgt = w[e] * (1 + lo[e]); new = e == 0 or np.abs(w[e] - w[e - 1]).sum() > 1e-6 or lo[e] != lo[e - 1] or out; me = e > 0 and mo[e + 1] != mo[e]; ye = me and day[e + 1].year != day[e].year; pay_day = due > 0 and day[e].month == 4 and day[e].day >= 15
        if daily or new or me or pay_day:
            income(e); last = e; V = total(e)
            if ye and tax:
                for j in L:
                    if kind[cols[j]] == "mark":
                        for l in L[j]: gain(j, l[0] * (TR[e, j] - l[1]), True); l[1] = TR[e, j]
                due += settle()
            if pay_day:
                f = min(1, due / V)
                for j in L:
                    v = sum(l[0] for l in L[j]) * TR[e, j]
                    if v > 1e-9: sell(j, v * f, e)
                paid += due / V; cash -= due; due = 0.0; V = total(e)
            have = np.array([sum(l[0] for l in L[j]) * TR[e, j] for j in L]); gap = tgt * V - have; turn = np.abs(gap).sum() / 2 / V
            if daily or e == 0 or ((new or turn > .0) and turn >= skip and (new or np.abs(gap).max() > drift * V)) or (skip and np.abs(gap).max() > max(drift, skip) * V):
                for j in L:
                    if gap[j] < -1e-9: sell(j, min(-gap[j], have[j]), e)
                scale = min(1, max(cash + lo[e] * V, 0) / max(gap[gap > 0].sum(), 1e-12)); trades += 1
                for j in L:
                    if gap[j] > 1e-9: buy(j, gap[j] * scale, e)
            elif cash > 1e-6 and have.sum() > 0:      # left from a tax payment
                for j in L:
                    if have[j] > 0: buy(j, cash * have[j] / have.sum(), e)
            if twin and me and tax:
                for j in L:
                    if kind[cols[j]] == "mark": continue
                    v = sum(l[0] for l in L[j] if TR[e, j] < l[1] * .95) * TR[e, j]
                    if v > .02 * V:
                        keep = L[j]; low = [l for l in keep if TR[e, j] < l[1] * .95]; L[j] = low; sell(j, v, e); L[j] = [l for l in keep if not any(l is m for m in low)]; buy(j, v, e)
            recent[:] = [q for q in recent if (day[e] - q[2]).days <= 30 and q[4] > 0]
        held = np.array([sum(l[0] for l in L[j]) for j in L]); steps_.append((e, held, cash)) if daily or new or me or pay_day else None
    idx = [s[0] for s in steps_] + [n]
    for (a, u, c), b in zip(steps_, idx[1:]): eq[a:b + 1] = TR[a:b + 1] @ u + (c * G[a:b + 1] / G[a] if c < 0 and loan is not None else c)
    if cash < 0 and loan is not None: i = cash * (G[n] / G[at] - 1); interest -= i; cash += i
    income(n); last = n; end = total(n) - due
    if tax:
        for j in list(L):
            v = sum(l[0] for l in L[j]) * TR[n, j]
            if v > 1e-12: recent.clear(); sell(j, v, n)
        end = cash - due - settle()
    yrs = n / 252; return pd.Series(eq[1:], index=d), end, {"CAGR": end ** (1 / yrs) - 1, "run": eq[-1] ** (1 / yrs) - 1, "maxDD": float((eq / np.maximum.accumulate(eq) - 1).min()), "trades": trades / yrs, "tax a year": paid / yrs, "interest": interest}


def job(a):
    lab, n, t, var, case, kw = a; R = D["R"][n]
    W = D["X"][n, 0, *var][t] if isinstance(var, tuple) else pd.DataFrame(0.0, index=D["X"][n, 0, "P1", 1][t].index, columns=R.columns).assign(**{var: 1.0}); return a[:5], simulate(W, R, RF[n], Y10, case, **kw)[2]


if __name__ == "__main__":
    D = pd.read_pickle(sys.argv[1]); RF = {n: (m.load_all()[c] / 100 / 252).ffill() for n, m, c in ((N[0], P, "IRX"), (N[1], E, "^IRX"))}; Y10 = pd.read_csv("research/cache/tnx.csv", index_col=0, parse_dates=True).iloc[:, 0] / 100 if __import__("os").path.exists("research/cache/tnx.csv") else None
    if Y10 is None: s = fetch_yahoo_daily_window("^TNX", "1986-06-01", "2026-12-31"); s.to_csv("research/cache/tnx.csv"); Y10 = s / 100
    BASES = {**{c: D["R"][N[0]][c] for c in ("NDX",)}, "QQQ": D["R"][N[1]]["QQQ"]}; v20, v19, off = ("P1", 1), ("now", 1), ("P1", 0)
    V = {"before tax": (v20, dict(tax=False)), "now": (v20, {}), "oldest lots first": (v20, dict(lots="old")), "v19 single line": (v19, {}), "v19 before tax": (v19, dict(tax=False)), "no daily rule": (off, {}), "no daily rule, before tax": (off, dict(tax=False)), "a least tax first": (v20, dict(lots="tax")), **{f"b skip under {x}%": (v20, dict(skip=x / 100)) for x in (10, 20, 30)}, "c second fund for losses": (v20, dict(twin=True)), "d futures, same return": (v20, dict(fut="same")), "d futures, futures costs": (v20, dict(fut="cost")), "a + c": (v20, dict(lots="tax", twin=True)), "a + c + d": (v20, dict(lots="tax", twin=True, fut="cost"))}
    J = [(k, n, t, var, c, kw) for k, (var, kw) in V.items() for n in N for t in ("AGG", "MOD", "VAGG") for c in CASES] + [(f"hold {b}{x}", n, "AGG", b, c, kw) for n in N for b in (("VFINX", "NDX") if n == N[0] else ("SPY", "QQQ")) for c in CASES for x, kw in (("", {}), (" before tax", dict(tax=False)))]
    with get_context("fork").Pool(4) as p: X = dict(p.map(job, J, chunksize=2))
    G = {(k[0], k[1], k[2], k[4]): v for k, v in X.items()}
    print("engine's own numbers for AGG:", [f"{stats((D['X'][n, 0, 'P1', 1]['AGG'] * D['R'][n].loc[D['X'][n, 0, 'P1', 1]['AGG'].index]).sum(axis=1))['CAGR']:+.1%}" for n in N])
    for c in CASES:
        for t in ("AGG", "MOD", "VAGG"):
            print(f"\n{t}, {c} case {CASES[c]}: kept a year after selling everything / worst fall / trading days a year"); b = {n: G["now", n, t, c] for n in N}
            for k in V:
                q = {n: G[k, n, t, c] for n in N}; v = "".join("Y" if q[n]["CAGR"] - b[n]["CAGR"] >= .0025 and q[n]["maxDD"] >= b[n]["maxDD"] - .01 else "-" for n in N) if k[:2] in ("a ", "b ", "c ", "d ") else ""
                print(f"  {k:26s}" + "   ".join(f"{q[n]['CAGR']:+6.2%} / {q[n]['maxDD']:4.0%} / {q[n]['trades']:4.1f}" for n in N) + f"   against now {' '.join(f'{(q[n]['CAGR'] - b[n]['CAGR']) * 100:+.2f}' for n in N)}  {v}{'  PASS' if v == 'YY' else ''}")
    print(); [print(f"  {k[0]:26s}{k[1]} {k[3]:5s}{v['CAGR']:+6.2%} / {v['maxDD']:4.0%}") for k, v in G.items() if k[0].startswith("hold")]
