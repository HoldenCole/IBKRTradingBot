"""Daily 200-day guard for all four tiers (TESTS.md entries 133-160).

In a Growth or Reflation month a tier holds the month's book only while the S&P 500
is at or above its 200-day average. Below it, a fixed share of the tier moves to its own
Stagflation book: all of CONS, 50% of MOD, 50% of AGG, 15% of VAGG
(AGG was 25% up to the December 2026 book). Back above, it returns
to the month's book. Stagflation and Deflation books are never touched. Since matrix v20 a month
can be a mix of cells; the guard then moves the share of its Growth and Reflation part only.

The trade belongs near the close. A day late, CONS falls 13.8% instead of 9.4% in 1987, and
MOD, AGG and VAGG earn less than they would with no guard in 2007-2026.

    python3 -m src.portfolio.daily_guard      # the reading and the books to hold now
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date

import pandas as pd

from src.portfolio.matrix import mix_of, resolve_allocation, resolve_mix
from src.regime.quadrant import Quadrant

GUARDED = {"CONS": 1.0, "MOD": 0.5, "AGG": 0.5, "VAGG": 0.15}     # share that moves to the Stagflation book below the average
BEFORE_2027 = {"AGG": 0.25}     # matrix v21 starts with the January 2027 book; months logged before it have no "mix"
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
                f"({self.average:,.2f}): {'IN, hold the month book' if self.inside else 'OUT, the guarded share is defensive'}")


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


def applies(tier: str, quadrant: Quadrant, sig: dict | None = None) -> bool:
    return tier in GUARDED and any(q in RISK_ON for q in mix_of(tier, quadrant, sig))


def share_of(tier: str, sig: dict | None) -> float:
    return GUARDED[tier] if (sig or {}).get("mix") else BEFORE_2027.get(tier, GUARDED[tier])


def book(tier: str, quadrant: Quadrant, month_book: dict[str, float], inside: bool,
         sig: dict | None) -> dict[str, float]:
    """What the tier should hold now. sig: the month's logged signals. Unknown bond trend fails closed to short Treasuries."""
    if inside or not applies(tier, quadrant, sig):
        return month_book
    safe = resolve_allocation(tier, Quadrant.STAGFLATION, (sig or {}).get("tlt_trend_up")); mix = mix_of(tier, quadrant, sig); on = sum(x for q, x in mix.items() if q in RISK_ON)
    if on > 0.999:
        return blend(month_book, safe, share_of(tier, sig))
    part, share = resolve_mix(tier, quadrant, sig, RISK_ON), share_of(tier, sig)
    out = {t: month_book.get(t, 0.0) + share * (on * safe.get(t, 0.0) - part.get(t, 0.0)) for t in [*month_book, *(t for t in safe if t not in month_book)]}
    if min(out.values()) < -0.001:
        raise ValueError(f"{tier}: the month's book does not match its logged signals")
    return {t: w for t, w in out.items() if w > 1e-6}


def blend(month_book: dict[str, float], safe: dict[str, float], share: float) -> dict[str, float]:
    """`share` of the defensive book, the rest in the month's book."""
    both = {t: (1 - share) * month_book.get(t, 0.0) + share * safe.get(t, 0.0) for t in [*month_book, *safe]}
    return {t: w for t, w in both.items() if w > 0}


def row_signals(row) -> dict:
    """The signals stored in a ledger row; empty when none were logged."""
    raw = row.get("signals")
    return json.loads(raw) if isinstance(raw, str) and raw else {}


def main() -> None:
    from src.portfolio.paper_logger import current_allocations, load_ledger

    month, quadrant, allocs, _ = current_allocations()
    r = fetch()
    print(r)
    for tier in GUARDED:
        now = book(tier, Quadrant[quadrant], allocs[tier], r.inside, row_signals(load_ledger().iloc[-1]))
        print(f"{tier}, {month} ({quadrant}): " + ", ".join(f"{t} {w:.1%}" for t, w in now.items()))


if __name__ == "__main__":
    main()
