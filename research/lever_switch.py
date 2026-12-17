"""Entry 122 — the swing signal as a lever-up / trim switch on the matrix's Nasdaq leg. See PREREGISTRATION_122.md.

    python3 -m research.lever_switch
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import research.engine as E  # noqa: E402
import research.engine_pre2007 as P  # noqa: E402
from research.swing.lib import bollinger, rsi, sma  # noqa: E402

SIDE = 0.0009
TIERS = ("MOD", "AGG", "VAGG")


def states(c: pd.Series) -> pd.Series:
    """+1 while the dip rule holds, -1 while the stretched rule holds, else 0; known at the close."""
    c = c.dropna()
    _, up, lo, _, _ = bollinger(c, 20, 2.0)
    r2 = rsi(c, 2); s5 = sma(c, 5); s200 = sma(c, 200)
    dip = ((r2 < 10) & ((c < lo) | (c > s200))).values
    hot = ((r2 > 90) & (c > up)).values
    above5, below5 = (c > s5).values, (c < s5).values
    out = np.zeros(len(c)); st, i0 = 0, None
    for i in range(len(c)):
        if st != 0 and (i - i0 >= 10 or (st > 0 and above5[i]) or (st < 0 and below5[i])):
            st = 0
        if st == 0:
            if dip[i]:
                st, i0 = 1, i
            elif hot[i]:
                st, i0 = -1, i
        out[i] = st
    return pd.Series(out, index=c.index)


def run_era(rets, weights, ladder, sig, mode):
    """weights: list of (start, end, {asset: w}); ladder: [1x, 2x, 3x] asset names."""
    pos = {a: k for k, a in enumerate(ladder)}
    s = sig.shift(1).reindex(rets.index).fillna(0.0)      # signal at close t applies on day t+1
    if mode == "up":
        s = s.clip(lower=0)
    elif mode == "trim":
        s = s.clip(upper=0)
    out = []
    prev_notch = {}
    for st, en, w in weights:
        win = rets.loc[(rets.index > st) & (rets.index <= en)]
        for d, row in win.iterrows():
            r = sum(row.get(a, 0.0) * x for a, x in w.items() if pd.notna(row.get(a, np.nan)))
            cost = 0.0
            for a, x in w.items():
                if a not in pos:
                    continue
                k = int(min(max(pos[a] + int(s.loc[d]), 0), 2))
                r += x * (row[ladder[k]] - row[a])
                key = (a, st)
                pk = prev_notch.get(key, pos[a])
                if k != pk:
                    cost += x * SIDE * abs(k - pk)
                prev_notch[key] = k
            out.append((d, r - cost))
    return pd.Series(dict(out)).sort_index()


def stats(r):
    r = r.dropna(); yrs = len(r) / 252
    cagr = (1 + r).prod() ** (1 / yrs) - 1
    dn = r[r < 0].std() * np.sqrt(252); eq = (1 + r).cumprod()
    return cagr, cagr / dn, float((eq / eq.cummax() - 1).min())


def capture(build, px, **kw):
    rec = {}
    def tf(tier, st, lab, w):
        rec.setdefault(tier, []).append((st, dict(w)))
        return w
    rets, q, td, months = build(px, transform=tf, **kw)
    out = {}
    for tier, lst in rec.items():
        lst = sorted(lst)
        out[tier] = [(st, lst[i + 1][0] if i + 1 < len(lst) else rets.index[-1], w) for i, (st, w) in enumerate(lst)]
    return rets, td, out


def main():
    px = E.load_all()
    rets_m, td_m, w_m = capture(E.build, px)
    pxo = P.load_all()
    rets_o, td_o, w_o = capture(P.build, pxo)
    eras = {"2007-2026": (rets_m, w_m, ["QQQ", "QLD", "TQQQ"], states(px["QQQ"]), td_m),
            "1987-2006": (rets_o, w_o, ["NDX", "NDX2", "NDX3"], states(pxo["NDX"]), td_o)}
    for e, (rets, w, lad, sig, td) in eras.items():
        on = sig.reindex(rets.index).fillna(0)
        print(f"{e}: lever-up days {(on > 0).mean():.1%}, trim days {(on < 0).mean():.1%}")
    rows = []
    for tier in TIERS:
        for mode in ("base", "up", "trim", "both"):
            row = {"tier": tier, "variant": mode}
            for e, (rets, w, lad, sig, td) in eras.items():
                r = run_era(rets, w[tier], lad, sig if mode != "base" else sig * 0, "both" if mode == "base" else mode)
                c, so, dd = stats(r)
                if mode == "base":
                    c0, so0, dd0 = stats(td[tier])
                    row[f"{e} engine check"] = f"{c0:+.1%}"
                row.update({f"{e} CAGR": c * 100, f"{e} Sortino": so, f"{e} maxDD": dd * 100})
            rows.append(row)
    t = pd.DataFrame(rows)
    pd.set_option("display.width", 240)
    print(t.round(2).to_string(index=False))
    print("\nverdicts (both eras: higher CAGR and Sortino, drawdown no more than 2 points worse):")
    for tier in TIERS:
        b = t[(t.tier == tier) & (t.variant == "base")].iloc[0]
        for mode in ("up", "trim", "both"):
            x = t[(t.tier == tier) & (t.variant == mode)].iloc[0]
            ok = all(x[f"{e} CAGR"] > b[f"{e} CAGR"] and x[f"{e} Sortino"] > b[f"{e} Sortino"] and x[f"{e} maxDD"] >= b[f"{e} maxDD"] - 2 for e in eras)
            print(f"   {tier} {mode}: {'PASSES' if ok else 'fails'}")
    t.to_csv(ROOT / "research" / "lever_switch_results.csv", index=False, float_format="%.3f")


if __name__ == "__main__":
    main()
