"""Calendar-week returns, and rebuilding a report as of a past date."""
import pandas as pd

from src.data.weeks import prior_week_end, week_return
from src.report.data import monthly_asof


def test_thanksgiving_week_starts_from_the_prior_friday():
    idx = pd.to_datetime(["2026-11-19", "2026-11-20", "2026-11-23", "2026-11-24", "2026-11-25", "2026-11-27"])
    s = pd.Series([7175.83, 6910.39, 7237.17, 7201.09, 7182.78, 7297.49], index=idx)
    assert prior_week_end(s.index[-1]) == pd.Timestamp("2026-11-22")
    assert abs(week_return(s) - (7297.49 / 6910.39 - 1)) < 1e-12


def test_ordinary_week_matches_five_sessions():
    s = pd.Series(range(100, 115), index=pd.bdate_range("2026-12-07", periods=15), dtype=float).iloc[:10]
    assert abs(week_return(s) - (s.iloc[-1] / s.iloc[-6] - 1)) < 1e-12


def test_week_ending_on_christmas_eve():
    idx = pd.to_datetime(["2026-12-17", "2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24"])
    assert abs(week_return(pd.Series([1.0, 2, 3, 4, 5, 6], index=idx)) - 2.0) < 1e-12


def test_monthly_asof_drops_later_months_and_restates_the_current_one():
    monthly = pd.Series([10.0, 11, 12], index=pd.to_datetime(["2026-10-31", "2026-11-30", "2026-12-31"]))
    daily = pd.Series([10.5, 10.7, 11.0], index=pd.to_datetime(["2026-11-25", "2026-11-27", "2026-11-30"]))
    m = monthly_asof(monthly, daily, pd.Timestamp("2026-11-27"))
    assert m.tolist() == [10.0, 10.7] and m.index[-1] == pd.Timestamp("2026-11-30")
