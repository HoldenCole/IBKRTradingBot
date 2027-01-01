"""Entry 143 — cheaper fast-crash protection for the Aggressive tier. See PREREGISTRATION_143.md.

    python3 -m research.fast_crash
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np, pandas as pd
from research.mod_max import setup
from research.sell_triggers import COST, E, P, shrink, stats
from research.swing.data import CACHE, fetch_ohlc

FALLS = (("1987-08-25", "1987-12-04"), ("1998-07-17", "1998-08-31"), ("2018-09-20", "2018-12-24"), ("2020-02-19", "2020-03-23"))
ONE = {"QLD": "QQQ", "NDX2": "NDX", "ERX": "XLE", "FSENX2": "FSENX"}
RULES = {"G": "full guard (removed)", "A": "half out below the line", "B": "2x to 1x below the line", "C": "out if below and rough", "D": "10% month stop", "E": "2x to 1x when rough", "F": "volatility target 30%"}
PAR = {"ma": 200, "half": .5, "vol": .20, "stop": .10, "rough": .25, "target": .30}


def load():
    era = setup(); c = fetch_ohlc("^GSPC", "1985-01-01")["close"].dropna()
    for n, mod, irx in (("1987-2006", P, "IRX"), ("2007-2026", E, "^IRX")):
        e = era[n]; era[n] = {"rets": e["rets"], "act": e["act"]["AGG"], "alt": e["alt"]["S"]["AGG"], "c": c, "rf": (mod.load_all()[irx] / 100 / 252).reindex(e["rets"].index).ffill().fillna(0.0)}
    return era


def sim(e, k="", lag=0, **par):
    p = {**PAR, **par}; R = e["rets"].fillna(0.0); idx = R.index; c = e["c"]; m = c.rolling(p["ma"]).mean(); lr = np.log(c).diff(); at = lambda s: s.shift(1 + lag).reindex(idx, method="ffill").values
    below = at((c < m).astype(float)) == 1; v20 = at(lr.rolling(20).std() * 252 ** .5); v10 = at(lr.rolling(10).std() * 252 ** .5); bills = "CASH" if "CASH" in R else "BILLS"
    S = sorted(e["act"]); mo = np.searchsorted(np.array(S, dtype="datetime64[ns]"), idx.values, side="left") - 1; X = R.values; col = {a: j for j, a in enumerate(R.columns)}
    out = np.full(len(idx), np.nan); prev, cur, mtd, hist, state, scale = None, -1, 1.0, [], False, {}
    for i in range(len(idx)):
        if mo[i] < 0: continue
        if mo[i] != cur: cur = mo[i]; mtd = 1.0; hist = []
        s = S[cur]; lab, w0 = e["act"][s]; w = w0
        if k == "C": state = below[i] and (state or v20[i] >= p["vol"])
        if lab in "GR" and k:
            d = e["alt"][s][1]; one = lambda: {ONE.get(a, a): x for a, x in w0.items()}
            if k == "G" and below[i]: w = d
            if k == "A" and below[i]: w = {a: (1 - p["half"]) * w0.get(a, 0) + p["half"] * d.get(a, 0) for a in set(w0) | set(d)}
            if k == "B" and below[i]: w = one()
            if k == "C" and state: w = d
            if k == "D" and len(hist) > lag and min(hist[:len(hist) - lag]) <= 1 - p["stop"]: w = d
            if k == "E" and v10[i] >= p["rough"]: w = one()
            if k == "F":
                j = i - lag
                v = np.std(sum(X[max(0, j - 20):j, col[a]] * x for a, x in w0.items())) * 252 ** .5 if j > 5 else 0
                q = min(1, np.floor(4 * p["target"] / v) / 4) if v > 0 else 1
                if q < 1: w = {a: x * q for a, x in w0.items()}; w[bills] = w.get(bills, 0) + 1 - q
        r = sum(X[i, col[a]] * x for a, x in w.items())
        if prev is not None and w != prev: r -= COST * sum(abs(w.get(a, 0) - prev.get(a, 0)) for a in set(w) | set(prev))
        out[i] = r; prev = w; mtd *= 1 + r; hist.append(mtd)
    return pd.Series(out, index=idx).dropna()


yr = lambda r: (1 + r).groupby(r.index.year).prod() - 1
fall = lambda r, a, b: (1 + r.loc[a:b].iloc[1:]).prod() - 1


def judge(R, B, era, puts=False):
    """R, B: {era: returns}. Returns the numbers and which of the four marks pass."""
    f = [(fall(R[n], a, b), fall(B[n], a, b)) for a, b in FALLS for n in R if a >= n[:4] and a <= n[-4:] + "-12-31"]; s = {n: stats(R[n]) for n in R}; b = {n: stats(B[n]) for n in B}
    gain = np.mean([x - y for x, y in f]); better = sum(x > y + .001 for x, y in f); cost = min(s[n]["CAGR"] - b[n]["CAGR"] for n in R)
    ctrl = {n: stats(shrink(B[n], era[n]["rf"].reindex(B[n].index), s[n]["CAGR"]) * B[n] + (1 - shrink(B[n], era[n]["rf"].reindex(B[n].index), s[n]["CAGR"])) * era[n]["rf"].reindex(B[n].index))["maxDD"] for n in R}
    m = "2007-2026"; gap = (yr(R[m]) - yr(B[m])); marks = (gain >= .05 and better >= (len(f) if puts else 3), cost >= (-.01 if puts else -.005), all(s[n]["maxDD"] >= b[n]["maxDD"] - 1e-9 and s[n]["maxDD"] > ctrl[n] for n in R), gap.min() >= -.08)
    return s, f, gain, gap, marks, ctrl


def one(a):
    k, lag, par = a; era = load(); return a, {n: sim(e, k, lag, **par) for n, e in era.items()}


def line(lab, R, B, era, puts=False):
    s, f, gain, gap, mk, ctrl = judge(R, B, era, puts)
    print(f"{lab:36s}" + "  ".join(f"{x['CAGR']:+6.1%} / {x['maxDD']:4.0%} (same return {ctrl[n]:4.0%})" for n, x in s.items()) + "  falls " + " ".join(f"{x:+4.0%}" for x, _ in f) + f"  avg {gain * 100:+5.1f}  behind {int((gap < -.01).sum())} yrs, ahead {int((gap > .01).sum())}, worst {gap.min() * 100:+.0f} ({gap.idxmin()})  marks {''.join('Y' if x else '-' for x in mk)}"); return mk


def put_run(e, base, kind):
    """Monthly put account on top of `base`, share of the account."""
    q = pd.read_parquet(CACHE / "options_eod" / "SPY_puts50.parquet"); q = q[(q.ask >= q.bid) & (q.ask > 0) & (q.ask <= 3 * q.bid + .10)]; q = {d: g for d, g in q.groupby("date")}
    px = fetch_ohlc("SPY", "2007-01-01")["close"]; c = e["c"]; below = c < c.rolling(200).mean(); days = [d for d in base.index if d in q]; add = pd.Series(0.0, index=base.index); S = sorted(e["act"]); miss = n = 0; paid = got = 0.0

    def pick(d, otm):
        g = q[d]; g = g[(g.dte >= 35) & ((g.strike / px[d] - 1 + otm).abs() <= .02)]
        if not len(g): return None
        g = g[g.dte == g.dte.min()]; r = g.iloc[np.abs(g.strike.values - (1 - otm) * px[d]).argmin()]; return r.expiration, r.strike, r.bid, r.ask

    def val(d, x, side):
        g = q[d]; h = g[(g.expiration == x[0]) & (g.strike == x[1])]; i = max(x[1] - px[d], 0.0)
        return (i, i) if not len(h) else (h[side].iloc[0], (h.bid.iloc[0] + h.ask.iloc[0]) / 2)
    for s, nx in zip(S, S[1:] + [base.index[-1]]):
        lab = e["act"][s][0]; w = [d for d in days if s - pd.Timedelta(days=6) <= d <= nx]
        if lab not in "GR" or not w or w[0] > s: continue
        st = max(d for d in w if d <= s); w = [d for d in w if d >= st]; mult = 2 if lab == "G" else 1; legs = {"I1": ((.10, 1),), "I2": ((.15, 1),), "I3": ((.05, 1), (.15, -1)), "I4": ((.10, 1),)}[kind]; i = 0
        while i < len(w) - 1:
            if kind == "I4":
                i = next((j for j in range(i, len(w) - 1) if below[w[j]]), len(w))
                if i >= len(w) - 1: break
                j = next((j for j in range(i + 1, len(w)) if not below[w[j]]), len(w) - 1)
            else: j = len(w) - 1
            L = [(pick(w[i], o), g) for o, g in legs]
            if any(x is None for x, _ in L): miss += 1; i = j; continue
            u = mult / px[w[i]]; old = sum(g * (x[3] if g > 0 else x[2]) for x, g in L); paid += u * old; n += 1; add[w[i]] -= u * .0065 * len(L)
            for t in range(i + 1, j + 1):
                last = t == j; v = sum(g * val(w[t], x, "bid" if g > 0 else "ask")[0 if last else 1] for x, g in L); add[w[t]] += u * (v - old); old = v
            got += u * old; add[w[j]] -= u * .0065 * len(L); i = j
            if kind != "I4": break
    return base + add, n, miss, paid, got


if __name__ == "__main__":
    era = load(); jobs = [(k, lag, {}) for k in ("", *RULES) for lag in (0, 1)]
    with ProcessPoolExecutor(4) as ex: R = {(k, lag): r for (k, lag, _), r in ex.map(one, jobs)}
    B = R["", 0]; print("AGG now: " + "; ".join(f"{n} {stats(r)['CAGR']:+.1%} / {stats(r)['maxDD']:.0%}" for n, r in B.items()) + "; falls " + " ".join(f"{fall(B['1987-2006' if a < '2007' else '2007-2026'], a, b):+.0%}" for a, b in FALLS)); ok = []
    for k, lab in RULES.items():
        a = line(f"{k} {lab}", R[k, 0], B, era); b = line("     one session late", R[k, 1], B, era)
        if all(a) and all(b) and k != "G": ok.append(k)
    print("pass:", ok or "none"); m = "2007-2026"; print("\nyears since 2007, points against AGG"); print(pd.DataFrame({k: (yr(R[k, 0][m]) - yr(B[m])) * 100 for k in RULES}).assign(AGG=yr(B[m]) * 100).round(0).astype(int).T.to_string())
    e = {**era[m]}; b0 = B[m].loc["2008-01-02":"2025-12-12"]; print("\nputs, 2008-2025; AGG " + "{CAGR:+.1%} / {maxDD:.0%}".format(**stats(b0)))
    for k, lab in {"I1": "10% below, monthly", "I2": "15% below, monthly", "I3": "5/15% spread, monthly", "I4": "10% below, under the line"}.items():
        r, n, miss, paid, got = put_run(e, b0, k); line(f"{k} {lab}", {m: r}, {m: b0}, era, True); print(f"      bought {n}, no quote {miss}, paid {paid:.1%} of the account in all, got back {got:.1%}")
