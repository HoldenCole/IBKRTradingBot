"""Entry 153 — move part of the Nasdaq slice into equal weight on a trigger. See PREREGISTRATION_153.md.

    python3 -m research.equal_weight_switch
"""
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import half_guard as h
from research.fast_crash import FALLS, fall, sim, yr
from research.sell_triggers import COST, stats
from research.swing.data import CACHE, fetch_ohlc
from research.tech_split import LEV
from src.portfolio.daily_guard import GUARDED

N = ("1987-2006", "2007-2026"); K = {"A": "chips break, S&P holds", "B": "Nasdaq under 200-day, EW over", "C": "EW leads by 5 pts, 3 months", "D": "Nasdaq -10%, EW near high", "E": "Nasdaq stretched 20 pts"}; RNG = np.random.default_rng(153)
lvl = lambda r: (1 + r.fillna(0)).cumprod()


def latch(on, off):
    """On when `on`, stays on until `off`."""
    s, out = False, np.zeros(len(on), bool)
    for i, (a, b) in enumerate(zip(on.values, off.values)): s = bool(a) or (s and not b); out[i] = s
    return pd.Series(out, index=on.index)


def triggers(q, ew, sp, ch):
    H = lambda s: s / s.rolling(252, min_periods=200).max() - 1; M = lambda s: s.rolling(200).mean(); d3 = ew.pct_change(63) - q.pct_change(63); d12 = q.pct_change(252) - ew.pct_change(252)
    return {"A": latch((H(ch) <= -.2) & (H(sp) >= -.1), (H(ch) >= -.1) | (H(sp) < -.1)), "B": (q < M(q)) & (ew >= M(ew)), "C": latch(d3 >= .05, d3 <= 0), "D": latch((H(q) <= -.1) & (H(ew) >= -.05), H(q) >= -.05), "E": latch(d12 >= .2, d12 < .1)}


def one(a):
    t, n, v, lag = a; e = ERA[t, n]; f = lambda w: {**{b: x for b, x in w.items() if b not in LEV}, **{(f"X{LEV[b]}" if v == "2x" else "X1"): x for b, x in w.items() if b in LEV}}
    return a, sim({**e, "act": {s: (q, f(w) if v and q in "GR" else w) for s, (q, w) in e["act"].items()}}, "A", lag, half=GUARDED[t])


def moved(b, x, on, share, sl): return b + share * (x - b) * on - (on != on.shift(1, fill_value=False)) * 2 * COST * share * sl


if __name__ == "__main__":
    ERA = h.load(); g = lambda t, s="1984-01-01": fetch_ohlc(t, s)["close"].pct_change()
    z = pd.read_csv(CACHE / "french_size.csv", index_col=0, parse_dates=True)[["Dec 7", "Dec 8", "Dec 9", "Hi 10"]].mean(axis=1) / 100; rsp = g("RSP", "2003-01-01"); ndx = fetch_ohlc("^NDX", "1985-01-01")["close"].pct_change(); ix = fetch_ohlc("^GSPC", "1984-01-01")["close"].pct_change(); chips = g("FSELX"); smh = g("SMH", "2006-01-01"); qqq = g("QQQ", "2000-01-01"); T = {}
    for n in N:
        old = n == N[0]; e0 = ERA["AGG", n]; EW = z.loc[:"2006-12-31"] if old else rsp; q = ndx if old else qqq; days = EW.index.intersection(q.index).intersection(ix.index); c = chips if old else smh.combine_first(chips.loc[:"2006-01-31"]); days = days[days >= "1985-02-01"]
        T[n] = triggers(*(lvl(s.reindex(days)) for s in (q, EW, ix, c)))
        for t in ("AGG", "VAGG"):
            e = ERA[t, n]; R = e["rets"].copy(); v = EW.reindex(R.index).fillna(0)
            for k in (1, 2, 3): R[f"X{k}"] = v if k == 1 else k * v - (k - 1) * (e["rf"] + .01 / 252) - .0095 / 252
            ERA[t, n] = {**e, "rets": R}
    with get_context("fork").Pool(4) as p: S = dict(p.map(one, [(t, n, v, l) for t in ("AGG", "VAGG") for n in N for v in ("", "2x", "1x") for l in (0, 1)], chunksize=1))
    txt = lambda s: f"{s['CAGR']:+6.1%} / {s['maxDD']:4.0%} / {s['Sortino']:.2f}"; sl = {}
    for t in ("AGG", "VAGG"):
        for n in N: e = ERA[t, n]; A = sorted(e["act"]); r = S[t, n, "", 0]; i = np.searchsorted(np.array(A, dtype="datetime64[ns]"), r.index.values, side="left") - 1; sl[t, n] = pd.Series([sum(x for b, x in e["act"][A[j]][1].items() if b in LEV) if e["act"][A[j]][0] in "GR" else 0 for j in i], index=r.index)
    flag = lambda n, k, l, ixx: T[n][k].astype(float).shift(1 + l).reindex(ixx, method="ffill").fillna(0) == 1
    def meets(s, b): a, d = s["CAGR"] - b["CAGR"], s["maxDD"] - b["maxDD"]; return (a > 0 and d >= -.01) or (d >= .03 and a >= -.005)
    for t in ("AGG", "VAGG"):
        print(f"\n{t}\n   {'now':45s}" + "   ".join(txt(stats(S[t, n, '', 0])) for n in N) + "   one late " + "   ".join(txt(stats(S[t, n, '', 1])) for n in N))
        for sh in (.25, .5): print(f"   {f'fixed {sh:.0%} in equal weight, 2x':45s}" + "   ".join(txt(stats(S[t, n, '', 0] * (1 - sh) + S[t, n, '2x', 0] * sh)) for n in N))
        for k, lab in K.items():
            res = {}
            for v in ("2x", "1x"):
                for sh in (.25, .5, 1.0) if v == "2x" else (.5,):
                    s = {(n, l): stats(moved(S[t, n, "", l], S[t, n, v, l], flag(n, k, l, S[t, n, "", l].index), sh, sl[t, n])) for n in N for l in (0, 1)}; ok = all(meets(s[n, l], stats(S[t, n, "", l])) for n in N for l in (0, 1)); res[v, sh] = ok
                    print(f"   {k} {lab:30s} {v} {sh:4.0%}   " + "   ".join(txt(s[n, 0]) for n in N) + "   one late " + "   ".join(txt(s[n, 1]) for n in N) + ("   meets 1" if ok else ""))
            if t == "AGG":
                pc = []
                for n in N:
                    b, x = S[t, n, "", 0], S[t, n, "2x", 0]; on = flag(n, k, 0, b.index); real = stats(moved(b, x, on, .5, sl[t, n]))["CAGR"]; sm = [stats(moved(b, x, pd.Series(np.roll(on.values, d), index=on.index), .5, sl[t, n]))["CAGR"] for d in RNG.integers(60, len(on) - 60, 500)]; pc.append(np.mean(real > np.array(sm)))
                act = [flag(n, k, 0, S[t, n, "", 0].index) & (sl[t, n] > 0) for n in N]; print(f"        on {act[0].mean():.0%} / {act[1].mean():.0%} of days, {int((act[0] != act[0].shift()).sum() / 2)} / {int((act[1] != act[1].shift()).sum() / 2)} times; beats {pc[0]:.0%} / {pc[1]:.0%} of random timings; PASS {res['2x', .5] and res['1x', .5] and min(pc) >= .95}; today {'ON' if T[N[1]][k].iloc[-1] else 'off'}, last change {T[N[1]][k][T[N[1]][k] != T[N[1]][k].shift()].index[-1].date()}")
    for n in N: print(f"\nAGG {n}, points a year against now, 50% at 2x"); b, x = S["AGG", n, "", 0], S["AGG", n, "2x", 0]; print(pd.DataFrame({k: (yr(moved(b, x, flag(n, k, 0, b.index), .5, sl["AGG", n])) - yr(b)) * 100 for k in K}).round(0).astype(int).T.to_string())
