"""The 200-week line and the 20-session warning: no network."""
import numpy as np
import pandas as pd
import pytest

from src.portfolio import long_line as m


def closes(values, end="2026-12-24"):
    return pd.Series(np.asarray(values, float), index=pd.bdate_range(end=end, periods=len(values)))


def test_line_is_the_mean_of_200_weekly_closes_with_the_running_week():
    c = closes(100 + np.cumsum(np.random.default_rng(1).normal(0, 1, 1300)))
    weekly = c.groupby(c.index.to_period("W-FRI")).last()
    assert m.week_line(c).iloc[-1] == pytest.approx(weekly.tail(200).mean())
    cut = c.iloc[:-3]                                              # a line known on that day, no later prices
    assert m.week_line(c).loc[cut.index[-1]] == pytest.approx(m.week_line(cut).iloc[-1])


def test_too_little_history_is_refused():
    with pytest.raises(ValueError):
        m.reading(closes(np.full(500, 100.0)))


def test_above_the_line_then_reached_then_window():
    up = np.linspace(100, 200, 1300)
    r = m.reading(closes(up))
    assert not r["reached"] and not r["in_window"] and r["since"] is None and r["gap"] < 0 and r["days_under"] == 0
    r = m.reading(closes(np.r_[up, 90.0]))
    assert r["reached"] and r["in_window"] and r["since"] == 0 and "REACHED" in m.text(r)
    r = m.reading(closes(np.r_[up, 90.0, np.full(251, 210.0)]))
    assert not r["reached"] and r["since"] == 251 and r["in_window"]
    assert not m.reading(closes(np.r_[up, 90.0, np.full(252, 210.0)]))["in_window"]


def test_warning_needs_twenty_closes_in_a_row():
    up = np.linspace(100, 200, 1300)
    nineteen, twenty = m.reading(closes(np.r_[up, np.full(19, 170.0)])), m.reading(closes(np.r_[up, np.full(20, 170.0)]))
    assert (nineteen["days_under"], nineteen["warning"]) == (19, False)
    assert (twenty["days_under"], twenty["warning"]) == (20, True) and "warning ON" in m.text(twenty)
    assert m.reading(closes(np.r_[up, np.full(20, 170.0), 205.0]))["days_under"] == 0
