"""The 200-day sell trigger's paper log: positions follow the previous close, rows are never repeated."""
from datetime import datetime

import pandas as pd

from src.portfolio import trend_logger as t


def series(vals, end="2026-12-31"):
    return pd.Series([float(v) for v in vals], index=pd.bdate_range(end=end, periods=len(vals)))


def data():
    spx = series([100] * 240 + [101, 101, 90, 90, 120, 120])        # above, above, below, below, above, above
    upro = series([50] * 240 + [50, 55, 44, 40, 50, 60])
    return spx, upro, {"nasdaq": spx, "chips": spx}


def test_sell_and_buy_follow_the_close(monkeypatch):
    spx, upro, w = data(); monkeypatch.setattr(t, "START", str(spx.index[240].date()))
    r = t.new_rows(spx, upro, w, [])
    assert [x["action"] for x in r] == ["BUY", "", "SELL", "", "BUY", ""]
    assert r[0]["ret_day"] == round(-t.COST, 6)                      # bought at the close, so no return yet
    assert r[1]["ret_day"] == 0.1
    assert r[2]["ret_day"] == round(44 / 55 - 1 - t.COST, 6)         # the day it breaks is still suffered
    assert r[3]["ret_day"] == 0
    assert r[5]["ret_day"] == 0.2


def test_split_runs_match_one_run_and_never_repeat(monkeypatch):
    spx, upro, w = data(); monkeypatch.setattr(t, "START", str(spx.index[240].date()))
    whole = t.new_rows(spx, upro, w, [])
    cut = spx.index[242]
    a = t.new_rows(spx.loc[:cut], upro.loc[:cut], w, [])
    b = t.new_rows(spx, upro, w, [{k: str(v) for k, v in x.items()} for x in a])
    assert [x["date"] for x in a + b] == [x["date"] for x in whole]
    assert abs(b[-1]["account"] - whole[-1]["account"]) < 1e-5
    assert t.new_rows(spx, upro, w, whole) == []


def test_reading_names_a_flip():
    row = {"date": "2026-12-22", "spx": "90", "sma200": "100", "gap": "-0.1", "state": "OUT", "action": "SELL", "account": "1.0", "nasdaq_gap": "-0.05", "chips_gap": ""}
    out = t.reading([row], [])
    assert "SELL today" in out and "in cash" in out and "Nasdaq -5.0%" in out


def test_a_dividend_adjustment_does_not_create_a_return(monkeypatch):
    spx, upro, w = data(); monkeypatch.setattr(t, "START", str(spx.index[240].date()))
    a = t.new_rows(spx.loc[:spx.index[240]], upro.loc[:spx.index[240]], w, [])
    b = t.new_rows(spx, upro * 0.99, w, a)                            # whole history restated 1% lower
    assert b[0]["ret_day"] == 0.1


def test_an_unfinished_session_is_ignored():
    px = series([1, 2, 3], end="2026-12-23")
    assert len(t.closed_only(px, datetime(2026, 12, 23, 11, 0))) == 2
    assert len(t.closed_only(px, datetime(2026, 12, 23, 16, 40))) == 3
