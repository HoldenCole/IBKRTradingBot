"""The loan in the after-tax simulator (research/taxes.py) against a hand calculation. No network."""
import numpy as np
import pandas as pd
import pytest

from research import taxes as x


def run(r, loan, tax=False, rate=.05):
    d = pd.bdate_range("2010-01-04", periods=len(r)); one = lambda v: pd.Series(v, index=d)
    return x.simulate(pd.DataFrame({"ZZZ": 1.0}, index=d), pd.DataFrame({"ZZZ": r}, index=d), one(rate / 252), one(.03), "main", tax=tax, loan=loan)


def test_the_loan_grows_with_interest_and_the_holding_with_the_market():
    n = 15; r = np.full(n, .002); eq, end, f = run(r, np.full(n, .2)); held, debt = 1.2 * (1 - x.COST), .2
    for i in range(n):
        held *= 1.002; debt *= 1 + (.05 + .015) / 252
    assert end == pytest.approx(held - debt, rel=1e-4) and f["interest"] == pytest.approx(debt - .2, rel=.05)


def test_the_loan_is_reset_after_a_fall_and_repaid_at_the_end():
    r = np.r_[np.full(10, -.03), np.zeros(20)]; loan = np.r_[np.full(20, .2), np.zeros(10)]; eq, end, f = run(r, loan)
    assert f["trades"] * 30 / 252 >= 3 and end < 1.0                          # bought, reset, repaid
    worst = 1.2 * .97 ** 10 - .2
    assert end == pytest.approx(worst, abs=.02)                               # resetting on the way down loses a little less
    assert eq.iloc[-1] == pytest.approx(eq.iloc[-9], rel=1e-6)                # nothing owed but a fraction of a cent of trading cost


def test_a_loan_costs_more_than_it_earns_when_the_market_is_flat():
    r = np.zeros(300); assert run(r, np.full(300, .2))[1] < run(r, None)[1]
    up = np.full(300, .001); assert run(up, np.full(300, .2), tax=True)[1] > run(up, None, tax=True)[1]
