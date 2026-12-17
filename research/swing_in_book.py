"""Entry 123 — the swing trade inside the main account, funded by selling the book (A) or by margin (B).
See PREREGISTRATION_123.md.

    python3 -m research.swing_in_book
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
from research.swing.data import load  # noqa: E402
from research.swing.lib import daily_features  # noqa: E402
from research.swing.study_dissect import engine  # noqa: E402

SIDE = 0.0009
TIERS = ("MOD", "AGG", "VAGG")


def stats(r):
    r = r.dropna(); yrs = len(r) / 252
    cagr = (1 + r).prod() ** (1 / yrs) - 1
    dn = r[r < 0].std() * np.sqrt(252); eq = (1 + r).cumprod()
    return cagr, cagr / dn, float((eq / eq.cummax() - 1).min())


def overlay(res, rf, f):
    """Daily return of the swing slots per unit of account, slot size f, 3x synthetic, and the open share."""
    days = res["days"]; r = rf.reindex(days).fillna(0.0).values
    pos, expo, sides = res["pos"][3], res["expo"][3], res["sides"]
    k = 2 * f                                     # engine slots are 1/2 of its account each
    ret = k * (3 * pos - expo * (2 * (r + 0.01 / 252) + 0.0095 / 252)) - k * sides * SIDE
    return pd.Series(ret, index=days), pd.Series(k * expo, index=days)


def combine(book, ov, share, rf, mode):
    idx = book.index.intersection(ov.index)
    b, o, s = book.loc[idx], ov.loc[idx], share.loc[idx]
    r = rf.reindex(idx).fillna(0.0)
    if mode == "A":
        turn = s.diff().abs().fillna(s.iloc[0])
        return (1 - s) * b + o - turn * SIDE
    return b + o - s * (r + 0.015 / 252)


def main():
    data = load()
    data["SPYX"], data["QQQX"] = data["^GSPC"], data["^NDX"]
    feats = daily_features(data)
    rf = (data["^IRX"]["close"] / 100 / 252).reindex(feats.index).ffill().fillna(0.0)
    sw_m = engine(data, feats, universe=("SPY", "QQQ"), start="2006-12-01")
    sw_o = engine(data, feats, universe=("SPYX", "QQQX"), start="1987-01-01")
    px = E.load_all(); _, _, td_m, _ = E.build(px)
    pxo = P.load_all(); _, _, td_o, _ = P.build(pxo)
    eras = {"2007-2026": (td_m, sw_m), "1987-2006": (td_o, sw_o)}
    rows = []
    for tier in TIERS:
        base = {}
        for e, (td, sw) in eras.items():
            base[e] = stats(td[tier])
        rows.append({"tier": tier, "variant": "tier alone", **{f"{e} {m}": v for e in eras for m, v in zip(("CAGR", "Sortino", "maxDD"), base[e])}})
        for f in (0.25, 0.5):
            for mode in ("A", "B"):
                row = {"tier": tier, "variant": f"{'A sell book' if mode == 'A' else 'B margin'}, {int(f * 100)}% a slot"}
                for e, (td, sw) in eras.items():
                    ov, sh = overlay(sw, rf, f)
                    c = combine(td[tier], ov, sh, rf, mode)
                    row.update({f"{e} {m}": v for m, v in zip(("CAGR", "Sortino", "maxDD"), stats(c))})
                rows.append(row)
    t = pd.DataFrame(rows)
    for c in t.columns:
        if "CAGR" in c or "maxDD" in c:
            t[c] = t[c] * 100
    pd.set_option("display.width", 240)
    print(t.round(2).to_string(index=False))
    for e, (td, sw) in eras.items():
        _, sh = overlay(sw, rf, 0.5)
        print(f"{e}: swing slots open on {(sh > 0).mean():.0%} of days")
    print("\nverdicts (both eras: higher CAGR and Sortino, drawdown no more than 2 points worse):")
    for tier in TIERS:
        b = t[(t.tier == tier) & (t.variant == "tier alone")].iloc[0]
        for _, x in t[(t.tier == tier) & (t.variant != "tier alone")].iterrows():
            ok = all(x[f"{e} CAGR"] > b[f"{e} CAGR"] and x[f"{e} Sortino"] > b[f"{e} Sortino"] and x[f"{e} maxDD"] >= b[f"{e} maxDD"] - 2 for e in eras)
            print(f"   {tier} {x.variant}: {'PASSES' if ok else 'fails'}")
    t.to_csv(ROOT / "research" / "swing_in_book_results.csv", index=False, float_format="%.3f")


if __name__ == "__main__":
    main()
