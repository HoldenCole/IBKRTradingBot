"""Entry 173: splits, dead tickers, data errors and look-ahead in the $1 to $5 stock test."""
import numpy as np, pandas as pd, pytest
from research.penny import setups as S


@pytest.fixture
def bars():
    S.END = np.datetime64("2024-12-31"); d = pd.bdate_range("2023-01-02", periods=300); rng = np.random.default_rng(1); c = 3 * np.exp(np.cumsum(rng.normal(0, .01, 300)))
    c = np.clip(c, 1.5, 4.5); o = np.r_[c[0], c[:-1]]; return pd.DataFrame({"date": d, "act_symbol": "X", "open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c, "volume": 5_000_000})


def test_trade_is_next_open_to_close_h_days_later(bars):
    U = S.features(bars, []).set_index("date"); i = 150; x = U.loc[bars.date[i]]
    assert x.h1 == pytest.approx(bars.close[i + 1] / bars.open[i + 1] - 1); assert x.h10 == pytest.approx(bars.close[i + 10] / bars.open[i + 1] - 1); assert x.cost == pytest.approx(.02 / bars.open[i + 1] + .002)


def test_reverse_split_is_not_a_gain(bars):
    b = bars.copy(); k = 155; b.loc[k:, ["open", "high", "low", "close"]] *= 25; b.loc[k:, "volume"] //= 25; plain = S.features(bars, []).set_index("date").loc[bars.date[150]]; split = S.features(b, [(str(b.date[k].date()), 1., 25.)]).set_index("date").loc[bars.date[150]]
    assert split.h10 == pytest.approx(plain.h10)
    assert np.isnan(S.features(b, []).set_index("date").loc[bars.date[150]].h10)          # no split on record: dropped as an error, not a +2,400% win


def test_dead_ticker_is_sold_at_last_close_with_the_extra_loss(bars):
    b = bars[:200].copy(); b.loc[199, "close"] = .5; x = S.features(b, []).set_index("date").loc[bars.date[195]]
    assert x.h20 == pytest.approx(.5 / b.open[196] * .7 - 1)
    S.END = bars.date[199].to_datetime64(); assert np.isnan(S.features(b, []).set_index("date").loc[bars.date[195]].h20)      # same data still trading: unfinished, not dead


def test_setups_use_nothing_after_the_close(bars):
    b = bars.copy(); b.loc[201:, ["open", "high", "low", "close"]] *= 1.5; a, z = (S.features(x, []).set_index("date").loc[bars.date[200]] for x in (bars, b)); assert all(a[k] == z[k] for k in range(1, 9)); assert a.vol == z.vol


def test_only_common_shares():
    s = pd.DataFrame({"act_symbol": ["A", "B", "CW", "D-P", "E", "F"], "security_name": ["Alpha Inc. Common Stock", "Beta PLC American Depositary Shares", "Core Warrant", "Delta Preferred", "Echo ETF", "United Foods Common Stock"], "is_etf": [0, 0, 0, 0, 1, 0], "is_test_issue": 0}); assert S.common(s) == {"A", "B", "F"}


def test_screen_lists_the_last_day(bars): U = S.features(bars, []); U[9] = U[10] = False; T = S.screen(U); assert len(T) == 1 and T.c.iloc[0] == pytest.approx(bars.close.iloc[-1])
