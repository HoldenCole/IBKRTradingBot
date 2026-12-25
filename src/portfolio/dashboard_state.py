"""The signals behind the private dashboard, as one JSON document. No account data, no orders.

The page itself reads the account live through the owner's IBKR connector and works out the trades; this gives it
the month's mix, the books on each side of the 200-day average, the S&P 500 closes and the quadrant balances.
The daily and monthly runs store the document in the page's database (state/signals).

    python3 -m src.portfolio.dashboard_state <file>
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd

from src.portfolio import daily_guard, long_line
from src.portfolio.matrix import MATRIX_VERSION, mix_of
from src.portfolio.trend_logger import closed_only
from src.regime.quadrant import Quadrant

START = "2027-01-04"
BALANCES = Path(__file__).resolve().parents[2] / "paper" / "trend_cycle.csv"
FUNDS = {"QLD": "2x Nasdaq-100", "QQQ": "Nasdaq-100", "SPY": "S&P 500", "GDX": "Gold miners", "GLD": "Gold", "TLT": "Long Treasuries",
         "TMF": "3x long Treasuries", "IEF": "7 to 10 year Treasuries", "SHY": "Short Treasuries", "XLP": "Consumer staples", "XLE": "Energy stocks",
         "ERX": "2x energy stocks", "ERY": "Inverse 2x energy stocks", "SCO": "Inverse 2x oil", "DBC": "Commodities", "DBMF": "Managed futures"}


def half(a: dict[str, float], b: dict[str, float]) -> dict[str, float]:
    return {t: round(.5 * a.get(t, 0.0) + .5 * b.get(t, 0.0), 6) for t in sorted({*a, *b}, key=lambda t: -(a.get(t, 0) + b.get(t, 0)))}


def month_doc(month: str, quadrant: str, allocs: dict, sig: dict) -> dict:
    """The month's books above and below the 200-day average, for the plan's two states."""
    q = Quadrant[quadrant]
    b = {s: {t: {k: round(w, 6) for k, w in daily_guard.book(t, q, allocs[t], s == "above", sig).items()} for t in ("AGG", "MOD")} for s in ("above", "below")}
    return {"month": month, "mix": {k.name: x for k, x in mix_of("AGG", q, sig).items() if x > 0},
            "books": {"HALF": {s: half(b[s]["AGG"], b[s]["MOD"]) for s in b}, "AGG": {s: b[s]["AGG"] for s in b}}}


def balances(path: Path = BALANCES) -> dict:
    with path.open() as fh:
        r = list(csv.DictReader(fh))[-1]
    code = lambda c: f"{c[0]}-{c[1:3]}-{c[3:]}"
    out = {n: {"cycle": code(r[f"spx_{b}_cycle"]), "trend": code(r[f"spx_{b}_trend"]), "falling": float(r[f"bal_{b}_cycle_q4"]),
               "rising": round(float(r[f"bal_{b}_cycle_q1"]) + float(r[f"bal_{b}_cycle_q2"]), 1)} for b, n in (("D", "Daily"), ("W", "Weekly"), ("M", "Monthly"))}
    return {"date": r["date"], "flag": r["flag"], "stage": r["weekly_stage"], "rows": out}


def closes_doc(close: pd.Series) -> dict:
    """Enough closes for both averages, and three years of weekly points for the chart."""
    week = close.index.to_period("W-FRI"); w = close.groupby(week).last()
    line, avg = long_line.week_line(close), close.rolling(200).mean()
    ends = close.groupby(week).tail(1).index[-157:]
    low = close[close <= line]
    return {"daily": [[d.date().isoformat(), round(float(v), 2)] for d, v in close.tail(230).items()],
            "weekly": [[p.end_time.date().isoformat(), round(float(v), 2)] for p, v in w.tail(201).items()],
            "last_touch": low.index[-1].date().isoformat() if len(low) else None,
            "sessions_since_touch": int((close.index > low.index[-1]).sum()) if len(low) else None,
            "chart": [[d.date().isoformat(), round(float(close[d])), round(float(avg[d])), round(float(line[d]))] for d in ends]}


def build() -> dict:
    from src.data.yahoo import fetch_yahoo_daily
    from src.portfolio.paper_logger import current_allocations, load_ledger, provisional_allocations

    month, quadrant, allocs, _ = current_allocations(); led = load_ledger()
    now = month_doc(month, quadrant, allocs, daily_guard.row_signals(led.iloc[-1]))
    nxt = (pd.Period(month) + 1).start_time.date()
    m, q, a, sig = provisional_allocations(nxt)
    prev = None
    if month > START[:7] and len(led) > 1:                        # a month's book as it was logged, so the page can recognise it
        r = led.iloc[-2]; prev = month_doc(str(r["month"]), str(r["quadrant"]), json.loads(r["allocations"]), daily_guard.row_signals(r))
    close = closed_only(fetch_yahoo_daily("^GSPC", "10y").dropna())
    return {"updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "matrix": MATRIX_VERSION, "start": START, "now": now, "previous": prev,
            "next": month_doc(m, q, a, sig), "spx": closes_doc(close), "balances": balances(), "funds": FUNDS}


def main() -> None:
    d = build(); Path(sys.argv[1]).write_text(json.dumps(d, separators=(",", ":")))
    n = d["next"]; print(d["updated_at"], "month", d["now"]["month"], d["now"]["mix"], "| next", n["month"], n["mix"], "| S&P 500", d["spx"]["daily"][-1], "| balances", d["balances"]["date"], "|", Path(sys.argv[1]).stat().st_size, "bytes")


if __name__ == "__main__":
    main()
