"""Entry 121 — the swing plan's signal, held in levered tech instead. See PREREGISTRATION_121.md.

    python3 -m research.swing.study_signal_tech
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.swing.data import load  # noqa: E402
from research.swing.lib import daily_features, perf  # noqa: E402
from research.swing.study_3x_family import read  # noqa: E402
from research.swing.study_dissect import account, engine  # noqa: E402

START = "2000-07-01"
ERAS = {"A 2000-06": ("2000-07-01", "2006-12-31"), "B 2007-16": ("2007-01-01", "2016-12-31"), "C 2017-26": ("2017-01-01", "2026-12-31")}
VARIANTS = {"V0 live plan (SPY->3x SPY, QQQ->3x QQQ)": None, "V1 every signal -> 3x QQQ": "QQQ",
            "V2 every signal -> 3x XLK (tech)": "XLK", "V3 every signal -> 3x SMH (semis)": "SMH"}
REAL = {"V0 live plan (SPY->3x SPY, QQQ->3x QQQ)": {"SPY": "UPRO", "QQQ": "TQQQ"}, "V1 every signal -> 3x QQQ": {"SPY": "TQQQ", "QQQ": "TQQQ"},
        "V2 every signal -> 3x XLK (tech)": {"SPY": "TECL", "QQQ": "TECL"}, "V3 every signal -> 3x SMH (semis)": {"SPY": "SOXL", "QQQ": "SOXL"}}


def stats(a):
    p = perf(a); row = {"CAGR": p["CAGR"] * 100, "maxDD": p["maxDD"] * 100}
    for k, (x, y) in ERAS.items():
        q = perf(a.loc[x:y]); row[f"{k} CAGR"] = q["CAGR"] * 100; row[f"{k} DD"] = q["maxDD"] * 100
    return row


def main():
    data = load()
    for s in ("UPRO", "TQQQ", "TECL", "SOXL"):
        data[s] = read(s)
    feats = daily_features(data)
    rf = (data["^IRX"]["close"] / 100 / 252).reindex(feats.index).ffill().fillna(0.0)
    pd.set_option("display.width", 220)
    rows = {}
    for lab, u in VARIANTS.items():
        res = engine(data, feats, ret_from=None if u is None else {"SPY": u, "QQQ": u}, start=START)
        rows[lab] = stats(account(res, rf))
        rows[lab]["trades"] = len(res["trades"])
    t = pd.DataFrame(rows).T
    print("=== Synthetic 3x, July 2000 - 2026 (CAGR / max drawdown, %) ===")
    print(t.round(1).to_string())
    b = rows["V0 live plan (SPY->3x SPY, QQQ->3x QQQ)"]
    print("\nverdicts (higher CAGR and no worse drawdown in all three eras):")
    for lab in list(VARIANTS)[1:]:
        r = rows[lab]
        ok = all(r[f"{k} CAGR"] > b[f"{k} CAGR"] and r[f"{k} DD"] >= b[f"{k} DD"] for k in ERAS)
        print(f"   {lab}: {'PASSES' if ok else 'fails'}")
    print("\n=== Real funds, 2011-2026 (descriptive) ===")
    for lab, m in REAL.items():
        res = engine(data, feats, ret_from=m, start="2011-06-01")
        a = account(res, rf, lev_override=1); p = perf(a)
        h1, h2 = perf(a.loc[:"2018-12-31"]), perf(a.loc["2019-01-01":])
        print(f"   {lab:44s} CAGR {p['CAGR']:+6.1%} maxDD {p['maxDD']:+5.0%} | 2011-18 {h1['CAGR']:+6.1%} {h1['maxDD']:+5.0%} | 2019-26 {h2['CAGR']:+6.1%} {h2['maxDD']:+5.0%}")
    t.to_csv(ROOT / "research" / "swing" / "signal_tech_results.csv", float_format="%.2f")


if __name__ == "__main__":
    main()
