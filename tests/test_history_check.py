"""The history checker must find a planted effect, stay quiet on noise, and never peek ahead."""
import numpy as np
import pandas as pd

from src.report import history_check as h


def walk(n=9000, seed=1):
    r = np.random.default_rng(seed).normal(0.0003, 0.01, n)
    return pd.Series(100 * np.exp(np.cumsum(r)), index=pd.bdate_range("1950-01-02", periods=n))


def test_events_are_separate():
    f = pd.Series(False, index=range(300)); f[[10, 11, 70, 80, 200]] = True
    assert list(h.starts(f)) == [10, 80, 200]


def test_flags_do_not_look_ahead():
    c = walk(1500)
    for _, fn, (x, _, _) in h.EVENTS.values():
        a, b = fn(c, x), fn(c.iloc[:1000], x)
        assert (a.iloc[:1000].fillna(False).astype(bool) == b.fillna(False).astype(bool)).all()


def test_noise_is_not_called_real():
    lab = [s["label"] for s in h.table(walk(), 400).values()]
    assert "REAL DIFFERENCE" not in lab


def test_a_planted_effect_is_found():
    c = walk(); lr = np.log(c).diff().fillna(0).values.copy()
    pos = np.arange(400, 8800, 200)
    for i in pos:
        lr[i + 1:i + 64] += 0.002
    c2 = pd.Series(100 * np.exp(np.cumsum(lr)), index=c.index); flag = pd.Series(False, index=c.index); flag.iloc[pos] = True
    s = h.study(c2, flag, 1000)
    assert s["p"] < 0.01 and s["excess"] > 0.05


def test_control_matches_the_same_market_state():
    c = walk(); g = h.strata(c); pos = np.flatnonzero(g == g[5000])[:30]
    assert abs(h.control(c, pos, 63, 3000).mean() - np.nanmean(h.forward(c, 63)[g == g[5000]])) < 0.01
