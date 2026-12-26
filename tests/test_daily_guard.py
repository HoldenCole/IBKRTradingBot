"""The daily 200-day guard, all of CONS and a share of the other tiers: no network, no gateway."""
import json
from datetime import date

import pandas as pd
import pytest

from src.execution.rotation_executor import ExecutionAborted, Position, run_rotation
from src.portfolio import daily_guard as g
from src.portfolio.order_calc import build_orders
from src.portfolio.matrix import MATRIX, resolve_allocation, resolve_mix
from src.regime.quadrant import Quadrant
from tests.test_rotation_executor import FakeBroker

TODAY = date(2026, 12, 22)
MONTH = resolve_allocation("CONS", Quadrant.GROWTH)
SAFE = {"SHY": 1.0}
IN, OUT = g.Reading(TODAY, 101, 100), g.Reading(TODAY, 99, 100)


def closes(last, n=250, end="2026-12-22"):
    s = pd.Series(100.0, index=pd.bdate_range(end=end, periods=n)); s.iloc[-1] = last
    return s


@pytest.fixture
def ledger(tmp_path):
    def make(quadrant="GROWTH", tier_book=None, up=False):
        p = tmp_path / "ledger.csv"
        pd.DataFrame([{"month": "2026-12", "logged_at": "2026-12-01", "quadrant": quadrant, "matrix_version": "v10",
                       "allocations": json.dumps({"CONS": tier_book or MONTH, "AGG": {"QLD": 1.0}, "MOD": {"QQQ": 0.7, "IEF": 0.3}}), "signals": json.dumps({"tlt_trend_up": up})}]).to_csv(p, index=False)
        return p
    return make


def go(broker, path, tmp_path, reading, tier="CONS"):
    def read(_):
        if isinstance(reading, Exception):
            raise reading
        return reading
    return run_rotation(broker, tier, execute=True, today=TODAY, ledger_path=path, executions_path=tmp_path / "x.csv", read_guard=read)


def held(book, equity=10_000.0):
    return {t: Position(equity * w / 100, equity * w) for t, w in book.items()}


def test_cells_sum_to_one_with_ten_percent_more_in_short_treasuries():
    for cell in MATRIX["CONS"].values():
        assert sum(cell.values()) == pytest.approx(1.0)
        assert cell["SHY"] >= 0.10


def test_reading_uses_the_200_day_average_and_the_line_itself_counts_as_in():
    assert g.read(closes(99), TODAY).inside is False
    assert g.read(closes(101), TODAY).inside is True
    assert g.read(closes(100), TODAY).inside is True
    assert g.read(closes(99), TODAY).average == pytest.approx((199 * 100 + 99) / 200)


def test_no_reading_from_stale_or_short_data():
    with pytest.raises(g.GuardUnavailable):
        g.read(closes(101, end="2026-12-10"), TODAY)
    with pytest.raises(g.GuardUnavailable):
        g.read(closes(101, n=150), TODAY)


def test_only_in_growth_or_reflation():
    assert g.book("CONS", Quadrant.GROWTH, MONTH, False, None) == SAFE
    assert g.book("CONS", Quadrant.REFLATION, MONTH, False, {"tlt_trend_up": True}) == {"SHY": 0.64, "TLT": 0.36}
    assert g.book("CONS", Quadrant.GROWTH, MONTH, True, None) == MONTH
    for t, q in (("CONS", Quadrant.DEFLATION), ("CONS", Quadrant.STAGFLATION), ("AGG", Quadrant.DEFLATION), ("AGG", Quadrant.STAGFLATION), ("VAGG", Quadrant.DEFLATION), ("MOD", Quadrant.STAGFLATION)):
        assert g.book(t, q, MONTH, False, None) == MONTH


def test_sells_to_the_defensive_book_and_comes_back(ledger, tmp_path):
    b = FakeBroker(0.0, held(MONTH)); go(b, ledger(), tmp_path, OUT)
    assert {(r.ticker, r.action) for r in b.executed} == {("SPY", "SELL"), ("IEF", "SELL"), ("GLD", "SELL"), ("SHY", "BUY")}
    assert b.executed[-1].action == "BUY"
    b = FakeBroker(0.0, held(SAFE)); go(b, ledger(), tmp_path, IN)
    assert {(r.ticker, r.action) for r in b.executed} == {("SHY", "SELL"), ("SPY", "BUY"), ("IEF", "BUY"), ("GLD", "BUY")}


def test_daily_runs_do_not_trade_small_drift(ledger, tmp_path):
    p = held({"SPY": 0.33, "IEF": 0.38, "GLD": 0.18, "SHY": 0.11}); b = FakeBroker(0.0, p)
    assert go(b, ledger(), tmp_path, IN).results == [] and b.executed == []


def test_idle_cash_is_put_to_work(ledger, tmp_path):
    b = FakeBroker(2_000.0, held(MONTH, 8_000)); go(b, ledger(), tmp_path, IN)
    assert b.executed and all(r.action == "BUY" for r in b.executed)


def test_no_reading_means_no_trades(ledger, tmp_path):
    b = FakeBroker(0.0, held(MONTH))
    with pytest.raises(ExecutionAborted, match="no reading"):
        go(b, ledger(), tmp_path, g.GuardUnavailable("down"))
    assert b.executed == []


def test_defensive_months_never_ask_for_the_guard(ledger, tmp_path):
    b = FakeBroker(0.0, held({"QQQ": 0.7, "IEF": 0.3}))
    assert go(b, ledger("DEFLATION"), tmp_path, AssertionError("must not be read"), "MOD").results == []


PART = {"QLD": 0.75, "SHY": 0.23125, "ERY": 0.01875}


def test_a_share_of_each_tier_moves_below_the_average():
    assert g.book("AGG", Quadrant.GROWTH, {"QLD": 1.0}, False, {"tlt_trend_up": False}) == pytest.approx(PART)
    assert g.book("AGG", Quadrant.GROWTH, {"QLD": 1.0}, False, {"tlt_trend_up": True}) == pytest.approx({"QLD": 0.75, "SHY": 0.08125, "ERY": 0.01875, "TMF": 0.15})
    assert g.book("AGG", Quadrant.GROWTH, {"QLD": 1.0}, True, {"tlt_trend_up": False}) == {"QLD": 1.0}
    for tier, kept in (("MOD", 0.5), ("AGG", 0.75), ("VAGG", 0.85)):
        month = resolve_allocation(tier, Quadrant.REFLATION); out = g.book(tier, Quadrant.REFLATION, month, False, None)
        assert sum(out.values()) == pytest.approx(1.0) and all(out[t] == pytest.approx(w * kept) for t, w in month.items())
    assert g.book("VAGG", Quadrant.GROWTH, {"TQQQ": 1.0}, False, {"tlt_trend_up": False}) == pytest.approx({"TQQQ": 0.85, "SHY": 0.13875, "ERY": 0.01125})
    assert g.book("MOD", Quadrant.GROWTH, {"QQQ": 0.7, "IEF": 0.3}, False, {"tlt_trend_up": False}) == pytest.approx({"QQQ": 0.35, "IEF": 0.15, "SHY": 0.475, "ERY": 0.025})


def test_aggressive_sells_a_quarter_and_buys_it_back(ledger, tmp_path):
    b = FakeBroker(0.0, held({"QLD": 1.0})); r = go(b, ledger(), tmp_path, OUT, "AGG")
    assert [(x.ticker, x.action) for x in b.executed][0] == ("QLD", "SELL") and {(x.ticker, x.action) for x in b.executed} == {("QLD", "SELL"), ("SHY", "BUY"), ("ERY", "BUY")}
    b = FakeBroker(0.0, held(PART)); assert go(b, ledger(), tmp_path, OUT, "AGG").results == []
    b = FakeBroker(0.0, held(PART)); go(b, ledger(), tmp_path, IN, "AGG")
    assert {(x.ticker, x.action) for x in b.executed} == {("QLD", "BUY"), ("SHY", "SELL"), ("ERY", "SELL")}


@pytest.mark.parametrize("tier", ["MOD", "AGG", "VAGG"])
@pytest.mark.parametrize("quadrant", [Quadrant.GROWTH, Quadrant.REFLATION])
def test_every_switch_pays_for_its_own_buys(tier, quadrant):
    month = resolve_allocation(tier, quadrant); out = g.book(tier, quadrant, month, False, {"tlt_trend_up": False})
    for a, b in ((month, out), (out, month)):
        o = build_orders(b, 10_000, {t: w * 10_000 for t, w in a.items()})
        assert sum(x["delta"] for x in o) == pytest.approx(0, abs=1)


MIXED = {"mix": {"GROWTH": 0.4, "DEFLATION": 0.6}, "tlt_trend_up": False, "breadth_washout": False, "commodity_momentum": {}}


def test_a_mixed_month_guards_only_its_growth_part():
    month = resolve_mix("AGG", Quadrant.DEFLATION, MIXED); assert month["QLD"] == pytest.approx(0.4) and sum(month.values()) == pytest.approx(1.0)
    out = g.book("AGG", Quadrant.DEFLATION, month, False, MIXED)
    assert out["QLD"] == pytest.approx(0.2) and out["GDX"] == pytest.approx(month["GDX"]) and sum(out.values()) == pytest.approx(1.0)
    assert out["SHY"] == pytest.approx(month["SHY"] + 0.2 * 0.925) and out["ERY"] == pytest.approx(0.2 * 0.075)
    assert g.applies("AGG", Quadrant.DEFLATION, MIXED) and not g.applies("CONS", Quadrant.DEFLATION, MIXED)
    assert g.book("AGG", Quadrant.DEFLATION, month, True, MIXED) == month


@pytest.mark.parametrize("tier", ["MOD", "AGG", "VAGG"])
def test_all_four_cells_at_once_add_up_and_never_go_short(tier):
    sig = {**MIXED, "mix": {"GROWTH": 0.24, "REFLATION": 0.36, "STAGFLATION": 0.24, "DEFLATION": 0.16}, "tlt_trend_up": True, "commodity_momentum": {"XLE": .1, "ERX": .2, "GLD": -.1, "DBC": .05}}
    month = resolve_mix(tier, Quadrant.REFLATION, sig); out = g.book(tier, Quadrant.REFLATION, month, False, sig)
    for b in (month, out):
        assert sum(b.values()) == pytest.approx(1.0, abs=1e-4) and min(b.values()) > 0 and len(b) <= 12
    o = build_orders(out, 10_000, {t: w * 10_000 for t, w in month.items()}); assert sum(x["delta"] for x in o) <= 101


def test_aggressive_moves_half_from_january_and_a_quarter_in_december():
    all_growth = {"mix": {"GROWTH": 1.0}, "tlt_trend_up": False}
    assert g.book("AGG", Quadrant.GROWTH, {"QLD": 1.0}, False, all_growth) == pytest.approx({"QLD": 0.5, "SHY": 0.4625, "ERY": 0.0375})
    assert g.book("AGG", Quadrant.GROWTH, {"QLD": 1.0}, False, {"tlt_trend_up": False}) == pytest.approx(PART)
    assert [g.share_of(t, all_growth) for t in ("CONS", "MOD", "VAGG")] == [g.share_of(t, {}) for t in ("CONS", "MOD", "VAGG")] == [1.0, 0.5, 0.15]


def test_a_month_logged_before_the_steps_is_one_cell():
    assert resolve_mix("AGG", Quadrant.GROWTH, {"tlt_trend_up": False}) == {"QLD": 1.0}
    assert resolve_mix("CONS", Quadrant.GROWTH, MIXED) == MONTH
