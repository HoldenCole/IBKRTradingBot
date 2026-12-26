"""The crash-window mix for an account that cannot borrow (research/plan_ira.py). No network."""
import pytest

from research.plan_ira import boost

TIMES = {"QLD": ("QQQ", 2), "TQQQ": ("QQQ", 3), "TMF": ("TLT", 3), "ERX": ("XLE", 2)}


def exposure(w):
    out = {}
    for c, v in w.items():
        a, k = TIMES.get(c, (c, 1))
        if c not in ("SHY", "BILLS"): out[a] = out.get(a, 0) + k * v
    return {a: v for a, v in out.items() if v > 1e-12}


@pytest.mark.parametrize("w", [{"QLD": .4, "QQQ": .3, "TLT": .1, "GLD": .2}, {"QLD": .9, "GDX": .1}, {"QQQ": .3, "SHY": .4, "GLD": .3}, {"TLT": .6, "GLD": .4}])
def test_same_exposure_as_a_20_percent_loan_and_never_more_than_100_percent(w):
    got, missed = boost(w, "2007-2026")
    assert sum(got.values()) == pytest.approx(1) and min(got.values()) >= -1e-12 and missed == 0
    assert exposure(got) == pytest.approx({k: 1.2 * v for k, v in exposure(w).items()})


def test_what_cannot_be_placed_is_reported():
    got, missed = boost({"GLD": 1.0}, "2007-2026")
    assert {k: v for k, v in got.items() if v > 1e-12} == pytest.approx({"GLD": 1.0}) and missed == pytest.approx(1)
