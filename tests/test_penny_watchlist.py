"""Range and quick-mover lists for stocks under 50 cents."""
import numpy as np, pandas as pd, pytest
from research.penny import watchlist as W


def frame(c): c = np.asarray(c, float); return pd.DataFrame({"date": pd.bdate_range("2026-01-02", periods=len(c)), "open": c, "high": c * 1.01, "low": c * .99, "close": c, "volume": 2_000_000})


def R(g): return W.row(W.adjust(g, []))


def test_wave_is_a_range_and_trend_is_not():
    t = np.arange(60); wave = R(frame(.35 + .07 * np.sin(t / 60 * 2 * np.pi * 4))); assert wave["range"] and wave["trips"] >= 3 and wave["floor"] < .31 and wave["ceil"] > .39
    assert not R(frame(np.linspace(.2, .45, 60)))["range"]; assert not R(frame(np.full(60, .3) + np.where(t % 2, .003, 0)))["range"]      # too narrow


def test_broken_floor_is_not_a_range(): c = .35 + .07 * np.sin(np.arange(60) / 60 * 2 * np.pi * 4); c[-1] = .2; assert not R(frame(c))["range"]


def test_reverse_split_is_not_a_move():
    g = frame(np.full(60, .3)); k = 50; g.loc[:k - 1, ["open", "high", "low", "close"]] /= 10; g.loc[:k - 1, "volume"] *= 10; a = W.adjust(g, [(str(g.date[k].date()), 1., 10.)]); assert a.close.std() == pytest.approx(0, abs=1e-9); assert a.dollar.nunique() == 1 or a.dollar.std() < 1e-6


def test_short_history_is_skipped(): assert R(frame(np.full(20, .3))) is None
