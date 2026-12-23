"""Daily 200-day guard for the Conservative tier (matrix v10, TESTS.md entry 133).

In a Growth or Reflation month CONS holds the month's book only while the S&P 500 is at
or above its 200-day average. Below it, CONS holds its own Stagflation book (short
Treasuries, plus TLT when bonds are in an uptrend). Back above, it returns to the month's
book. Stagflation and Deflation books are never touched, nor is any other tier.

Tested at the close. One day late costs about 0.3 points a year since 2007 and 1.0 in
1987-2006, and makes the October 1987 fall 13.8% instead of 9.4%.

    python3 -m src.portfolio.cons_guard      # the reading and the book to hold now
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date

import pandas as pd

from src.portfolio.matrix import resolve_allocation
from src.regime.quadrant import Quadrant

GUARDED = ("CONS",)
RISK_ON = (Quadrant.GROWTH, Quadrant.REFLATION)
INDEX = "^GSPC"
WINDOW = 200
MAX_AGE_DAYS = 4        # a long weekend; anything older is a data fault


class GuardUnavailable(Exception):
    """The index could not be read. The caller must not guess a state."""


@dataclass(frozen=True)
class Reading:
    day: date
    close: float
    average: float

    @property
    def gap(self) -> float:
        return self.close / self.average - 1

    @property
    def inside(self) -> bool:
        return self.close >= self.average

    def __str__(self) -> str:
        return (f"S&P 500 {self.close:,.2f} on {self.day}, {self.gap:+.2%} from its 200-day average "
                f"({self.average:,.2f}): {'IN, hold the month book' if self.inside else 'OUT, hold the defensive book'}")


def read(px: pd.Series, today: date) -> Reading:
    px = px.dropna().sort_index()
    if len(px) < WINDOW:
        raise GuardUnavailable(f"only {len(px)} closes for {INDEX}, {WINDOW} needed")
    day = px.index[-1].date()
    if not 0 <= (today - day).days <= MAX_AGE_DAYS:
        raise GuardUnavailable(f"last {INDEX} price is from {day}, today is {today}")
    return Reading(day, float(px.iloc[-1]), float(px.tail(WINDOW).mean()))


def fetch(today: date | None = None) -> Reading:
    from src.data.yahoo import fetch_yahoo_daily

    try:
        px = fetch_yahoo_daily(INDEX, "2y")
    except Exception as exc:  # noqa: BLE001 - any fetch fault means no reading
        raise GuardUnavailable(f"{INDEX} fetch failed: {exc}") from exc
    return read(px, today or date.today())


def applies(tier: str, quadrant: Quadrant) -> bool:
    return tier in GUARDED and quadrant in RISK_ON


def book(tier: str, quadrant: Quadrant, month_book: dict[str, float], inside: bool,
         tlt_trend_up: bool | None) -> dict[str, float]:
    """What the tier should hold now. Unknown bond trend fails closed to short Treasuries."""
    if inside or not applies(tier, quadrant):
        return month_book
    return resolve_allocation(tier, Quadrant.STAGFLATION, tlt_trend_up)


def row_bond_trend(row) -> bool | None:
    """The bond trend stored in a ledger row; None when it was not logged."""
    raw = row.get("signals")
    return json.loads(raw).get("tlt_trend_up") if isinstance(raw, str) and raw else None


def main() -> None:
    from src.portfolio.paper_logger import current_allocations, load_ledger

    month, quadrant, allocs, _ = current_allocations()
    r = fetch()
    print(r)
    for tier in GUARDED:
        now = book(tier, Quadrant[quadrant], allocs[tier], r.inside, row_bond_trend(load_ledger().iloc[-1]))
        print(f"{tier}, {month} ({quadrant}): " + ", ".join(f"{t} {w:.1%}" for t, w in now.items()))


if __name__ == "__main__":
    main()
