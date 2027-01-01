"""Month-end scenario odds from the quadrant balances: synthetic prices, no network."""

from datetime import date

import numpy as np
import pandas as pd
import pytest

from src.portfolio import scenario_odds as so
from src.portfolio.trend_cycle import State


def prices(n=1500, end="2027-01-04"):
    return pd.Series(100 * np.cumprod(1 + np.random.default_rng(1).normal(.0004, .01, n)), index=pd.bdate_range(end=end, periods=n))


def states(mc, mt, wc=1, wt=4):
    s = lambda q: State(q, 2, 5)
    return {"M": {"cycle": s(mc), "trend": s(mt)}, "W": {"cycle": s(wc), "trend": s(wt)}, "D": {"cycle": s(1), "trend": s(1)}}


def test_the_table_is_complete_and_adds_up():
    for part in so.TABLE["year"].values(), so.TABLE["month"].values():
        for x in part:
            for c in ([x] if "odds" in x else x.values()):
                assert sum(c["odds"]) == pytest.approx(1, abs=.002) and c["n"] > 0
    assert so.TABLE["year"]["pair"]["33"]["n"] == 233 and set(so.TABLE["year"]["above_zero"]) == {"0", "1", "2"}
    assert set(so.TABLE["month"]["cycle"]) == set(so.TABLE["month"]["trend"]) == set("1234")


def test_only_completed_months_are_read():
    c = prices(); assert so.month_ends(c, date(2027, 1, 4))[-1] == pd.Timestamp("2026-12-31")
    assert so.month_ends(c.loc[:"2026-12-23"], date(2026, 12, 23))[-1] == pd.Timestamp("2026-11-30")


def test_later_prices_do_not_change_a_month_end_reading():
    c = prices(); e = pd.Timestamp("2026-11-30"); d = c.copy(); d.loc["2026-12-01":] *= .5
    assert so.reading(c, e) == so.reading(d, e)


def test_a_rare_pair_falls_back_to_the_broad_reading(monkeypatch):
    monkeypatch.setattr(so, "index_states", lambda c: states(4, 2)); r = so.reading(prices(), pd.Timestamp("2026-12-31"))
    assert r["year"] == so.TABLE["year"]["above_zero"]["1"] and "too rare" in r["year_from"]
    monkeypatch.setattr(so, "index_states", lambda c: states(3, 3)); r = so.reading(prices(), pd.Timestamp("2026-12-31"))
    assert r["year"] == so.TABLE["year"]["pair"]["33"] and r["month_trend"] == so.TABLE["month"]["trend"]["4"]


def test_the_text_says_it_is_information_and_shows_the_change():
    c = prices(); e = so.month_ends(c, date(2027, 1, 4)); t = so.text(so.reading(c, e[-1]), so.reading(c, e[-2]))
    assert "information only" in t and "a month ago" in t and all(s in t for s in so.YEAR + so.MONTH)
