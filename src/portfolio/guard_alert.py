"""The 3:40pm alert: speaks only when a portfolio should switch books (TESTS.md entries 135, 144, 146, 148).

Run on trading days shortly before the close. It works out the book each guarded tier
should hold (month book, or below the 200-day average the defensive book: all of CONS, a share of the others) and compares it with
the last book it announced, kept in state/guard_alerts.csv. A new month's book counts as a
switch too. It places no orders.

First word of the output:
    SWITCH   at least one tier should change; the lines below say what to hold
    QUIET    nothing to do, or the market is closed
    PROBLEM  no usable price or no book for this month; do not trade on it

    python3 -m src.portfolio.guard_alert              # check, and record what was announced
    python3 -m src.portfolio.guard_alert --dry-run    # check only
"""

from __future__ import annotations

import csv
import json
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from src.portfolio import daily_guard
from src.portfolio.matrix import MATRIX_VERSION
from src.regime.quadrant import Quadrant

NY = ZoneInfo("America/New_York")
PATH = Path(__file__).resolve().parents[2] / "state" / "guard_alerts.csv"
FIELDS = ["announced_at", "tier", "month", "quadrant", "matrix", "side", "spx", "average", "book"]
MAX_PRICE_AGE = timedelta(minutes=20)
NAMES = {"CONS": "Conservative", "MOD": "Moderate", "AGG": "Aggressive", "VAGG": "Very Aggressive"}


@dataclass(frozen=True)
class Market:
    closes: pd.Series       # today's live price is the last value while the session is open
    opens: datetime
    ends: datetime
    price_time: datetime


def fetch_market() -> Market:
    from src.data.yahoo import _CHART, _closes, _get_json, _result, fill_missing_days

    sym = daily_guard.INDEX
    res = _result(_get_json(f"{_CHART.format(symbol=sym)}?range=2y&interval=1d"), sym)
    m = res["meta"]; t = lambda x: datetime.fromtimestamp(x, NY)
    s = fill_missing_days(_closes(res, sym, "1d"), res, sym); at = t(m["regularMarketTime"])
    s.loc[pd.Timestamp(at.date())] = float(m["regularMarketPrice"])
    p = m["currentTradingPeriod"]["regular"]
    return Market(s.sort_index(), t(p["start"]), t(p["end"]), at)


def last_books(path: Path = PATH) -> dict[str, dict]:
    if not path.exists():
        return {}
    with path.open() as fh:
        return {r["tier"]: r for r in csv.DictReader(fh)}


def words(book: dict[str, float]) -> str:
    return ", ".join(f"{t} {w:.4g}%" for t, w in ((t, round(w * 100, 2)) for t, w in sorted(book.items(), key=lambda x: -x[1])))


def check(market: Market, now: datetime, month: str, quadrant: str, allocs: dict, sig: dict | None,
          last: dict[str, dict]) -> tuple[str, list[dict]]:
    """(message, rows to record)."""
    if market.opens.date() != now.date():
        return "QUIET market closed today", []
    if now >= market.ends:
        return f"QUIET the market closed at {market.ends:%H:%M} New York; the next session's check covers it", []
    if now < market.opens:
        return "QUIET the market has not opened yet", []
    if now - market.price_time > MAX_PRICE_AGE:
        return f"PROBLEM the last S&P 500 price is from {market.price_time:%Y-%m-%d %H:%M} New York", []
    if month != f"{now:%Y-%m}":
        return f"PROBLEM the newest month book is {month}; {now:%Y-%m} has not been logged", []
    try:
        r = daily_guard.read(market.closes, now.date())
    except daily_guard.GuardUnavailable as exc:
        return f"PROBLEM {exc}", []
    q = Quadrant[quadrant]; lines, rows = [], []
    for tier in daily_guard.GUARDED:
        book = {t: round(w, 4) for t, w in daily_guard.book(tier, q, allocs[tier], r.inside, sig).items()}
        side = "MONTH BOOK" if r.inside or not daily_guard.applies(tier, q, sig) else "DEFENSIVE"
        old = last.get(tier)
        if old and json.loads(old["book"]) == book:
            continue
        why = ("first reading" if not old else "new month" if old["month"] != month else
               "S&P 500 below its 200-day average" if side == "DEFENSIVE" and old["side"] != side else
               "S&P 500 back above its 200-day average" if old["side"] != side else "weights changed")
        lines.append(f"{NAMES[tier]} ({tier}), {why}: hold {words(book)}" + (f" | was {words(json.loads(old['book']))}" if old else ""))
        rows.append({"announced_at": now.isoformat(timespec="minutes"), "tier": tier, "month": month, "quadrant": quadrant, "matrix": MATRIX_VERSION,
                     "side": side, "spx": round(r.close, 2), "average": round(r.average, 2), "book": json.dumps(book)})
    where = f"S&P 500 {r.close:,.2f} at {market.price_time:%H:%M} New York, {r.gap:+.2%} from its 200-day average ({r.average:,.2f}); market closes {market.ends:%H:%M}"
    return ("\n".join(["SWITCH " + where, *lines]) if lines else "QUIET no change. " + where), rows


def record(rows: list[dict], path: Path = PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True); new = not path.exists()
    with path.open("a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerows(rows)


def main() -> None:
    from src.portfolio.paper_logger import current_allocations, load_ledger

    month, quadrant, allocs, _ = current_allocations()
    try:
        market = fetch_market()
    except Exception as exc:  # noqa: BLE001 - any fetch fault must be reported, never read as "no change"
        print(f"PROBLEM S&P 500 fetch failed: {exc}"); return
    msg, rows = check(market, datetime.now(NY), month, quadrant, allocs, daily_guard.row_signals(load_ledger().iloc[-1]), last_books())
    if rows and "--dry-run" not in sys.argv:
        record(rows)
    print(msg)


if __name__ == "__main__":
    main()
