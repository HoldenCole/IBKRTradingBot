"""Entry 131, added after the results: attempts to break the 200-day trigger with the defensive book (P DEF).

    python3 -m research.sell_triggers_followup
"""
from concurrent.futures import ProcessPoolExecutor

from research.sell_triggers import *  # noqa: F401,F403

TIER = "AGG"


def setup():
    era = {}
    for name, mod, px, spy, irx in (("1987-2006", P, P.load_all(), "GSPC", "IRX"), ("2007-2026", E, E.load_all(), "SPY", "^IRX")):
        rets, td, act, alt = books(mod, px)
        if "CASH" not in rets:
            rets = rets.assign(BILLS=(px[irx] / 100 / 252).reindex(rets.index).ffill().fillna(0.0))
        era[name] = {"rets": rets.loc[:td["AGG"].index[-1]], "act": act, "alt": {t: {k: alt[k][t] for k in alt} for t in TIERS}, "c": px[spy].dropna()}
    return era


def above(c, n, band=0.0):
    g = (c / c.rolling(n).mean() - 1).values; s, out = True, []
    for x in g:
        if x == x:
            s = False if x < -band else True if x >= 0 else s
        out.append(s)
    return pd.Series(out, index=c.index)


def go(e, trig, tier=TIER, act="DEF", **k):
    return run(e["rets"], e["act"][tier], e["alt"][tier], trig, act, **k)[0]


def shifted(job):
    """The real in/out pattern moved to a random place in time: same number of switches, no information."""
    name, seeds = job; e = setup()[name]; t = above(e["c"], 200); t = t[t.index >= e["rets"].index[0]]; out = []
    for s in seeds:
        k = int(np.random.default_rng(s).integers(60, len(t) - 60)); v = stats(go(e, pd.Series(np.roll(t.values, k), index=t.index))); out.append((v["CAGR"], v["maxDD"], v["Sortino"]))
    return out


def taxed(rets, act, alt, trig, st=0.30, lt=0.15):
    """Rough after-tax growth: average cost per holding, gains taxed when a holding is cut, paid at year end."""
    stamps = sorted(act); idx = rets.index[rets.index > stamps[0]]; inn = None if trig is None else trig.shift(1).reindex(idx, method="ffill").fillna(True)
    m = np.searchsorted(np.array(stamps, dtype="datetime64[ns]"), idx.values) - 1; V, basis, since, w0 = 1.0, {}, {}, {}; short = long = carry = 0.0
    for i, d in enumerate(idx):
        s = stamps[m[i]]; lab, w = act[s]
        if inn is not None and lab in "GR" and not inn.iloc[i]:
            w = alt["S"][s][1]
        if w != w0:
            for a in set(w) | set(w0):
                o, n = w0.get(a, 0) * V, w.get(a, 0) * V
                if n < o:
                    g = (o - n) / o * (o - basis[a])
                    if (d - since[a]).days > 365:
                        long += g
                    else:
                        short += g
                    basis[a] *= n / o
                elif n > o:
                    basis[a] = basis.get(a, 0) + n - o
                    since[a] = d if o == 0 else since[a]
            V *= 1 - COST * sum(abs(w.get(a, 0) - w0.get(a, 0)) for a in set(w) | set(w0)); w0 = w
        V *= 1 + sum(RV[a][RI[d]] * x for a, x in w.items())
        if i + 1 == len(idx) or idx[i + 1].year != d.year:
            net = short + long + carry
            tax = 0.0 if net <= 0 else (st * short + lt * long + st * min(carry, 0) if short > 0 and long > 0 else (lt if long >= short else st) * net)
            carry = min(net, 0.0); V -= max(tax, 0.0); short = long = 0.0
    return V ** (252 / len(idx)) - 1


if __name__ == "__main__":
    era = setup(); base = {n: go(e, None) for n, e in era.items()}
    print("1. Trade later, or at higher cost (AGG): CAGR / maximum drawdown / Sortino")
    print("   the model               " + "   |   ".join(f(stats(base[n])) for n in era))
    for lab, k in (("at the signal's close", {}), ("one session later", {"lag": 1}), ("two sessions later", {"lag": 2}), ("0.20% a side", {"cost": .002}), ("one later and 0.20%", {"lag": 1, "cost": .002})):
        print(f"   {lab:24s}" + "   |   ".join(f(stats(go(e, above(e["c"], 200), **k))) for e in era.values()) + ("     model at 0.20%: " + " | ".join(f(stats(go(e, None, cost=.002))) for e in era.values()) if "0.20" in lab else ""))
    print("\n2. Other averages, and a buffer before selling (AGG; change against the model: CAGR points, drawdown points)")
    ok = tot = dd = c1 = c2 = 0
    for n in (100, 125, 150, 175, 200, 225, 250):
        for b in (0.0, 0.01, 0.02):
            x = [(stats(go(e, above(e["c"], n, b))), stats(base[k])) for k, e in era.items()]; good = all(s["CAGR"] > z["CAGR"] and s["maxDD"] > z["maxDD"] for s, z in x); ok += good; tot += 1; dd += all(s['maxDD'] > z['maxDD'] for s, z in x); c1 += x[0][0]['CAGR'] > x[0][1]['CAGR']; c2 += x[1][0]['CAGR'] > x[1][1]['CAGR']
            print(f"   {n}d sell {b:.0%} below: " + " | ".join(f"{(s['CAGR'] - z['CAGR']) * 100:+5.1f} {(s['maxDD'] - z['maxDD']) * 100:+5.1f}" for s, z in x) + ("  both better" if good else ""))
    print(f"   return and drawdown better in both eras: {ok} of {tot}; drawdown better in both: {dd} of {tot}; return better in 1987-2006: {c1} of {tot}, in 2007-2026: {c2} of {tot}")
    print("\n3. The same in/out pattern moved to random dates (400 draws an era, AGG)")
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(shifted, [(n, range(a, a + 200)) for n in era for a in (0, 200)]))
    for j, n in enumerate(era):
        z = np.array(res[2 * j] + res[2 * j + 1]); s = stats(go(era[n], above(era[n]["c"], 200)))
        print(f"   {n}: median draw {np.median(z[:, 0]):+.1%} / {np.median(z[:, 1]):.0%}; draws with a higher return {np.mean(z[:, 0] >= s['CAGR']):.1%}, a smaller fall {np.mean(z[:, 1] >= s['maxDD']):.1%}, a higher Sortino {np.mean(z[:, 2] >= s['Sortino']):.1%}")
    print("\n4. Where it helps: yearly return with the trigger minus the model (AGG, points)")
    allx = []
    for n, e in era.items():
        r = go(e, above(e["c"], 200)); y = lambda q: (1 + q).groupby(q.index.year).prod() - 1; d = (y(r) - y(base[n])) * 100; allx.append(d)
        print(f"   {n}: " + ", ".join(f"{k} {v:+.0f}" for k, v in d.items() if abs(v) >= 0.5) + f"; better {int((d > .5).sum())}, worse {int((d < -.5).sum())}, same {int((d.abs() <= .5).sum())}")
        lg = np.log1p(r) - np.log1p(base[n]); top = lg.groupby([lg.index.year, lg.index.month]).sum().sort_values(ascending=False); print(f"      total gain {lg.sum():+.2f} in logs, of which the best five months {top.head(5).sum():+.2f}: " + ", ".join(f"{a}-{b:02d}" for a, b in top.head(5).index))
    print("\n5. Rough after-tax return a year (30% short-term, 15% long-term): model, then with the trigger")
    for t in ("AGG", "VAGG"):
        for n, e in era.items():
            q = e["rets"].fillna(0.0); RV = {a: q[a].values for a in q}; RI = {d: i for i, d in enumerate(q.index)}
            print(f"   {t} {n}: {taxed(e['rets'], e['act'][t], e['alt'][t], None):+.1%} to {taxed(e['rets'], e['act'][t], e['alt'][t], above(e['c'], 200)):+.1%}")
    e = era["2007-2026"]; last = [x for x in sorted(e["act"]["AGG"]) if x < e["c"].index[-1]][-1]; print(f"\n6. Today: SPY {e['c'].iloc[-1] / e['c'].rolling(200).mean().iloc[-1] - 1:+.2%} from its 200-day average (dividend-adjusted); AGG's month book {e['act']['AGG'][last]}; with the trigger out {e['alt']['AGG']['S'][last][1]}")
