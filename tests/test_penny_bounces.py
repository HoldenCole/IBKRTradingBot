"""Bounce counter: only past closes, one entry per fall, exits as written."""
import numpy as np
from research.penny.bounces import entries, trade


def wave(n, lo=1., hi=1.6): return np.concatenate([np.r_[np.linspace(lo, hi, 10), np.linspace(hi, lo * .93, 10)] for _ in range(n)])


def test_counts_finished_rises_and_enters_once_per_fall():
    e = entries(wave(5)); assert [k for _, k in e] == [1, 2, 3, 4, 5]; assert len({i // 20 for i, _ in e}) == 5


def test_no_peeking():
    c = wave(6); full = entries(c); cut = entries(c[:70]); assert cut == [x for x in full if x[0] < 70]


def test_exits():
    o = np.ones(5); assert trade(o, np.array([1, 1, 1.5, 1, 1.]), o, 0) == (.40, "target")
    r, w = trade(o, o, np.array([1, 1, .75, 1, 1.]), 0); assert w == "stop" and round(r, 2) == -.25
    assert trade(o, o, np.array([1, 1, 1, 1, 1.1]), 0)[1] == "time"
