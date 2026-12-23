"""Does the live code give the books that were backtested? Every month since 2007, all tiers.

    python3 -m research.check_live_steps
"""
import pandas as pd
import research.engine as E
from research import steps as s
from src.portfolio import daily_guard as g
from src.portfolio.matrix import resolve_allocation, resolve_mix
from src.regime.quadrant import classify, regime_mix

if __name__ == "__main__":
    px = E.load_all(); F = s.forced(E, px); seen = {}; real = E.resolve_allocation

    def spy(tier, quad, up, mom, include_shorts=True, breadth_washout=None): seen[(tier, len(seen))] = (up, mom, breadth_washout); return real(tier, quad, up, mom, include_shorts=include_shorts, breadth_washout=breadth_washout)
    E.resolve_allocation = spy; rec = {}; E.build(px, transform=lambda t, st, lab, w: rec.setdefault((t, st), list(seen.values())[-1]) and w); E.resolve_allocation = real
    G, I = s.dials(px.SPY)["P1"], s.dials(px.DBC)["P1"]; spm, dbm = (px[c].dropna().resample("ME").last() for c in ("SPY", "DBC")); worst = [0, 0]; n = 0
    for (t, st), (up, mom, wo) in rec.items():
        a, b = spm.loc[:st + pd.offsets.MonthEnd(0)], dbm.loc[:st + pd.offsets.MonthEnd(0)]; mix = regime_mix(a, b); sig = {"mix": mix, "tlt_trend_up": up, "commodity_momentum": mom, "breadth_washout": wo}; q = classify(a, b)
        if mix is None or t == "CONS": continue
        x, y = float(G.loc[a.index[-1]]), float(I.loc[b.index[-1]]); P = {"G": x * (1 - y), "R": x * y, "S": (1 - x) * y, "D": (1 - x) * (1 - y)}
        for k, inside in enumerate((True, False)):
            want = {}
            for lab, p in P.items():
                h = 0 if inside or lab in "SD" else g.GUARDED[t]
                for c, w in F[lab][t][st].items(): want[c] = want.get(c, 0) + p * (1 - h) * w
                for c, w in F["S"][t][st].items(): want[c] = want.get(c, 0) + p * h * w
            got = g.book(t, q, resolve_mix(t, q, sig), inside, sig); worst[k] = max(worst[k], max(abs(got.get(c, 0) - want.get(c, 0)) for c in {*got, *want}))
        n += 1
    print(f"{n} tier-months; largest weight difference: month book {worst[0]:.5%}, with the guard {worst[1]:.5%}")
