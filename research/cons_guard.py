"""Entry 132 — a Conservative portfolio that avoids losses. See PREREGISTRATION_132.md.

    python3 -m research.cons_guard
"""
from __future__ import annotations

from research.sell_triggers import COST, E, P, books, pd, np, run, shrink, stats

SAFE = {"SHY", "BILLS", "CASH"}


def trig(c, kind, n=200):
    m, f = c.rolling(n).mean(), c.rolling(50).mean()
    t = {"P": c >= m, "U": (c > f) & (f > m), "X": f >= m}[kind]
    return t.where(m.notna()).ffill()


def own_trend(e, n=200, monthly=False, lag=0):
    """Each holding is swapped for bills while it is below its own average."""
    rets, act = e["rets"], e["act"]; R = rets.fillna(0.0); bills = "CASH" if "CASH" in rets else "BILLS"; idx = rets.index; stamps = sorted(act); up = {}
    for a in {a for _, w in act.values() for a in w} - SAFE:
        c = (1 + rets[a].dropna()).cumprod(); s = (c >= c.rolling(n).mean()).where(c.rolling(n).mean().notna())
        if monthly:
            s = s.groupby([s.index.year, s.index.month]).tail(1)
        up[a] = s.reindex(idx).ffill().shift(1 + lag).fillna(True).astype(bool).values
    m = np.searchsorted(np.array(stamps, dtype="datetime64[ns]"), idx.values) - 1; cols = {a: R[a].values for a in R}; out = np.full(len(idx), np.nan); prev, k = None, 0
    for i in range(len(idx)):
        if m[i] < 0:
            continue
        w = {}
        for a, x in act[stamps[m[i]]][1].items():
            b = a if a in SAFE or up[a][i] else bills; w[b] = w.get(b, 0) + x
        r = sum(cols[a][i] * x for a, x in w.items())
        if prev is not None and w != prev:
            r -= COST * sum(abs(w.get(a, 0) - prev.get(a, 0)) for a in set(w) | set(prev)); k += 1
        out[i] = r; prev = w
    return pd.Series(out, index=idx).dropna(), k


def more(r):
    s = stats(r); y = (1 + r).groupby(r.index.year).prod() - 1; m = (1 + r).groupby([r.index.year, r.index.month]).prod() - 1
    s.update(roll=float(((1 + r).rolling(252).apply(np.prod, raw=True) - 1).min()), ybad=float((y < 0).mean()), yworst=float(y.min()), ywhen=int(y.idxmin()), mbad=float((m < 0).mean()), mworst=float(m.min()))
    return s


def show(s, k=None):
    return (f"{s['CAGR']:+6.1%} fall {s['maxDD']:5.1%} worst 12m {s['roll']:+6.1%} worst yr {s['yworst']:+6.1%} ({s['ywhen']}) losing yrs {s['ybad']:4.0%} mths {s['mbad']:4.0%} worst mth {s['mworst']:+5.1%}" + (f" {k:4.1f}/yr" if k is not None else ""))


def setup():
    era = {}
    for name, mod, px, spy, irx in (("1987-2006", P, P.load_all(), "GSPC", "IRX"), ("2007-2026", E, E.load_all(), "SPY", "^IRX")):
        rets, td, act, alt = books(mod, px); rf = (px[irx] / 100 / 252).reindex(rets.index).ffill().fillna(0.0)
        if "CASH" not in rets:
            rets = rets.assign(BILLS=rf)
        bond, stock = ("VUSTX", "VFINX") if name == "1987-2006" else ("IEF", "SPY")
        era[name] = {"rets": rets.loc[:td["CONS"].index[-1]], "act": act["CONS"], "alt": {k: alt[k]["CONS"] for k in alt}, "c": px[spy].dropna(), "rf": rf, "bond": bond, "stock": stock}
    return era


TRIALS = {"T1": ("below 200-day, to bills", "P", "CASH"), "T2": ("below 200-day, to defensive", "P", "DEF"), "T3": ("indices rule, to bills", "U", "CASH"), "T4": ("indices rule, to defensive", "U", "DEF"),
          "T5": ("50 below 200, to bills", "X", "CASH"), "T6": ("50 below 200, to defensive", "X", "DEF"), "A1": ("each on its own 200-day, daily", None, False), "A2": ("each on its own 200-day, monthly", None, True)}


def trial(e, key, n=200, lag=0):
    _, kind, act = TRIALS[key]
    return own_trend(e, n, act, lag) if kind is None else run(e["rets"], e["act"], e["alt"], trig(e["c"], kind, n), act, lag)


def main():
    era = setup(); base = {n: run(e["rets"], e["act"], e["alt"])[0] for n, e in era.items()}; B = {n: more(r) for n, r in base.items()}
    res = {k: {n: trial(e, k) for n, e in era.items()} for k in TRIALS}; good = []

    def core(s, b):
        return s["CAGR"] >= 0.07 and s["maxDD"] >= 0.75 * b["maxDD"] and s["roll"] >= b["roll"]
    for n, e in era.items():
        i = base[n].index; q = e["rets"].fillna(0.0).loc[i]; print(f"=== {n} ===")
        print(f"   {'CONS today':36s}{show(B[n], run(e['rets'], e['act'], e['alt'])[1] / len(i) * 252)}")
        print(f"   {'60/40, reset daily':36s}{show(more(.6 * q[e['stock']] + .4 * q[e['bond']]))}\n   {'S&P 500 fund':36s}{show(more(q[e['stock']]))}\n   {'bills':36s}{stats(e['rf'].reindex(i))['CAGR']:+6.1%}")
        for k in TRIALS:
            r, c = res[k][n]; s = more(r); z = shrink(base[n], e["rf"].reindex(i), s["CAGR"]); ctl = stats(base[n] * z + (1 - z) * e["rf"].reindex(i))["maxDD"]
            res[k][n] = (s, ctl); print(f"   {k} {TRIALS[k][0]:33s}{show(s, c / len(r) * 252)} | control fall {ctl:5.1%}")
    print("\n=== Verdicts ===")
    for k in TRIALS:
        ok = all(core(s, B[n]) and s["maxDD"] > ctl for n, (s, ctl) in res[k].items())
        why = "" if ok else " (" + "; ".join(f"{n}: " + ", ".join(x for x, bad in (("return under 7%", s["CAGR"] < .07), ("fall not a quarter smaller", s["maxDD"] < .75 * B[n]["maxDD"]), ("worse 12 months", s["roll"] < B[n]["roll"]), ("no better than holding less", s["maxDD"] <= ctl)) if bad) for n, (s, ctl) in res[k].items() if not (core(s, B[n]) and s["maxDD"] > ctl)) + ")"
        print(f"   {k} {TRIALS[k][0]}: {'FITS THE GOAL' if ok else 'no'}{why}")
        good += [k] if ok else []
    for k in good:
        late = {n: more(trial(e, k, lag=1)[0]) for n, e in era.items()}; l = all(core(s, B[n]) for n, s in late.items())
        near = {m: all((lambda s, b: s["CAGR"] >= .07 and s["maxDD"] >= .75 * b["maxDD"])(stats(trial(e, k, m)[0]), B[n]) for n, e in era.items()) for m in (150, 175, 225, 250)}
        print(f"   {k}: one session later {'holds' if l else 'fails'} ({'; '.join(f'{n} {show(s)}' for n, s in late.items())}); other lengths {near} -> {'STANDS' if l and sum(near.values()) >= 3 else 'lead only'}")
    print("\nCONS books: " + "; ".join(f"{lab} {[w for _, (x, w) in sorted(era['2007-2026']['act'].items()) if x == lab][-1]}" for lab in "GRSD"))


if __name__ == "__main__":
    main()
