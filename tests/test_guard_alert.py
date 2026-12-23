"""The 3:40pm switch alert: no network."""
from datetime import datetime

import pandas as pd
import pytest

from src.portfolio import guard_alert as a
from src.portfolio.matrix import TIERS, resolve_allocation
from src.regime.quadrant import Quadrant


def ny(day, h=15, m=40):
    return datetime(2026, 12, day, h, m, tzinfo=a.NY)


def market(last, day=23, end=(16, 0), price=(15, 39), missing=None):
    s = pd.Series(100.0, index=pd.bdate_range(end=f"2026-12-{day}", periods=260)); s.iloc[-1] = last
    if missing:
        s = s.drop(pd.Timestamp(missing))
    return a.Market(s, ny(day, 9, 30), ny(day, *end), ny(day, *price))


def check(m, now, last=None, quadrant="GROWTH", month="2026-12", up=False):
    allocs = {t: resolve_allocation(t, Quadrant[quadrant], up) for t in TIERS}
    return a.check(m, now, month, quadrant, allocs, up, last or {})


def after(rows):
    return {r["tier"]: r for r in rows}


def test_first_run_then_silent_until_the_line_is_crossed(tmp_path):
    msg, rows = check(market(99), ny(23)); assert msg.startswith("SWITCH") and "first reading" in msg
    assert "hold SHY 100%" in msg and "Aggressive (AGG), first reading: hold QLD 50%, SHY 46.25%, ERY 3.75%" in msg
    assert [r["tier"] for r in rows] == ["CONS", "AGG"]  # no other tier has a daily rule
    a.record(rows, tmp_path / "s.csv"); last = a.last_books(tmp_path / "s.csv")
    msg, rows = check(market(98), ny(23), last); assert msg.startswith("QUIET") and rows == []
    msg, rows = check(market(101), ny(23), last); assert msg.startswith("SWITCH") and "back above" in msg and "SPY 36%" in msg and "was SHY 100%" in msg and "hold QLD 100%" in msg
    a.record(rows, tmp_path / "s.csv"); last = a.last_books(tmp_path / "s.csv")
    msg, _ = check(market(99), ny(23), last); assert "below its 200-day average" in msg


def test_new_month_is_a_switch_and_defensive_months_ignore_the_line():
    last = after(check(market(101), ny(23))[1])
    msg, rows = check(market(99), ny(23), last, "DEFLATION"); assert "S&P 500 below" not in msg and all(r["side"] == "MONTH BOOK" for r in rows)
    old = {t: {**r, "month": "2026-11"} for t, r in last.items()}
    assert "new month" in check(market(101), ny(23), old, "REFLATION")[0]


@pytest.mark.parametrize("m,now,word", [
    (market(99, 24, end=(13, 0), price=(13, 0)), ny(24), "QUIET"),            # early close
    (market(99, 24), ny(25), "QUIET"),                                          # holiday
    (market(99, 23), ny(23, 9, 0), "QUIET"),
    (market(99, 23, price=(14, 0)), ny(23), "PROBLEM"),                         # stale price
])
def test_closed_market_is_quiet_and_a_stale_price_is_a_problem(m, now, word):
    msg, rows = check(m, now); assert msg.startswith(word) and rows == []


def test_early_close_day_works_before_the_early_close():
    assert check(market(99, 24, end=(13, 0), price=(12, 39)), ny(24, 12, 40))[0].startswith("SWITCH")


def test_missing_month_book_is_a_problem():
    assert check(market(99), ny(23), month="2026-11")[0].startswith("PROBLEM")


def test_a_gap_in_the_price_history_does_not_stop_the_alert():
    assert check(market(99, missing="2026-12-22"), ny(23))[0].startswith("SWITCH")
