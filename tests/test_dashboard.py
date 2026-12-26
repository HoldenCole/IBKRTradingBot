"""The dashboard's decision logic, run in node against the Python rules it copies. No network."""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.portfolio import dashboard_state as ds, long_line
from src.portfolio.matrix import TIERS, resolve_mix
from src.portfolio.order_calc import build_orders
from src.regime.quadrant import Quadrant

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")


def js(body, **data):
    code = f"const {{Plan:P}}=require({json.dumps(str(ROOT / 'dashboard' / 'logic.js'))});const D={json.dumps(data)};console.log(JSON.stringify((()=>{{{body}}})()))"
    return json.loads(subprocess.run(["node", "-e", code], check=True, capture_output=True, text=True).stdout)


def month(name, mix, up=False):
    sig = {"mix": mix, "tlt_trend_up": up, "include_shorts": True}
    q = Quadrant[max(mix, key=mix.get)]
    return ds.month_doc(name, q.name, {t: resolve_mix(t, q, sig) for t in TIERS}, sig)


def state(last="2027-01-08", tail=None, now="2027-01", seed=3):
    """A signal file whose closes end on `last`; tail replaces the final closes."""
    v = 5000 * np.exp(np.cumsum(np.random.default_rng(seed).normal(.0004, .006, 2300)))
    if tail is not None:
        v[-len(tail):] = tail
    days = pd.bdate_range(end=last, periods=2300)
    s = pd.Series(v, index=days)
    return s, {"start": ds.START, "now": month(now, {"GROWTH": .6, "DEFLATION": .4}), "previous": None,
               "next": month("2027-02", {"GROWTH": .4, "DEFLATION": .6}), "spx": ds.closes_doc(s)}


RUN = """const c=P.clock(Date.parse(D.at)); const live=D.live?{price:D.live,ms:Date.parse(D.at)-(D.lag||0)*6e4,now:Date.parse(D.at)}:null;
const s=P.signals(D.state,D.bars||[],live,c); return {c,s,d:P.decide(D.state,s,D.acct,c)}"""
PRICES = dict(QLD=90, QQQ=640, TLT=85, IEF=95, GLD=380, GDX=80, TMF=35, XLP=80, SCO=15, SHY=82, SPY=740, ERY=20, XLE=90, ERX=60, DBC=25, DBMF=30)


def account(book=None, equity=20000.0, **other):
    held = {t: {"qty": w * equity / PRICES[t], "value": w * equity} for t, w in (book or {}).items()}
    return {"equity": equity, "cash": equity - sum(h["value"] for h in held.values()), "held": held, "other": other}


def go(st, at, **kw):
    return js(RUN, state=st, at=at, **kw)


def test_averages_match_python_at_a_close_and_live():
    s, st = state()
    r = go(st, "2027-01-10T18:00:00Z")["s"]                                   # Sunday
    assert r["close"]["avg"] == pytest.approx(s.tail(200).mean(), abs=.01) and r["fresh"]
    assert r["close"]["line"] == pytest.approx(long_line.week_line(s).iloc[-1], abs=.01)
    assert r["under"] == long_line.reading(s)["days_under"] and r["since"] == long_line.reading(s)["since"]
    live = pd.concat([s, pd.Series([6000.0], index=[pd.Timestamp("2027-01-11")])])       # a new week
    n = go(st, "2027-01-11T20:45:00Z", live=6000.0)["s"]["now"]
    assert n["avg"] == pytest.approx(live.tail(200).mean(), abs=.01) and n["line"] == pytest.approx(long_line.week_line(live).iloc[-1], abs=.01)


def test_missing_sessions_are_filled_from_ibkr_and_a_gap_stops_everything():
    s, st = state()
    bars = [["2027-01-11", 6000.0], ["2027-01-12", 5900.0]]
    at = "2027-01-13T15:00:00Z"
    full = pd.concat([s, pd.Series([6000.0, 5900.0], index=pd.to_datetime([b[0] for b in bars]))])
    r = go(st, at, bars=bars + [["2027-01-13", 1.0]])["s"]                     # today's unfinished bar is ignored
    assert r["fresh"] and r["close"]["avg"] == pytest.approx(full.tail(200).mean(), abs=.01) and r["close"]["line"] == pytest.approx(long_line.week_line(full).iloc[-1], abs=.01)
    d = go(st, at, bars=bars[:1], acct=account())["d"]
    assert d["kind"] == "problem" and d["why"] == "prices" and "orders" not in d


def test_touching_the_line_switches_to_aggressive_for_252_sessions():
    s, st = state(tail=[2000.0])
    r = go(st, "2027-01-10T18:00:00Z")["s"]
    assert r["since"] == 0 and r["tier"] == "AGG"
    st["spx"]["sessions_since_touch"] = 251
    assert go(st, "2027-01-10T18:00:00Z")["s"]["tier"] == "AGG"
    st["spx"]["sessions_since_touch"] = 252
    assert go(st, "2027-01-10T18:00:00Z")["s"]["tier"] == "HALF"
    s, st = state()
    after = go(st, "2027-01-12T15:00:00Z", bars=[["2027-01-11", 2000.0]])      # a touch the signal file has not seen
    assert after["s"]["touch"] == "2027-01-11" and after["d"]["target"] == st["now"]["books"]["AGG"]["below"]
    live = go(st, "2027-01-11T20:45:00Z", live=2000.0)                         # an intraday touch is not a close
    assert live["s"]["tier"] == "HALF"


def test_cash_until_the_start_then_buy():
    _, st = state(last="2026-12-31", now="2026-12")
    st["next"] = month("2027-01", {"GROWTH": .6, "DEFLATION": .4})
    d = go(st, "2027-01-01T18:00:00Z", acct=account())["d"]
    assert d["kind"] == "cash" and not d["final"] and d["orders"]
    d = go(st, "2027-01-04T15:00:00Z", acct=account())["d"]                    # started, but January is not logged
    assert d["kind"] == "problem" and d["why"] == "month"
    st["now"] = st["next"]
    assert go(st, "2027-01-03T15:00:00Z", acct=account())["d"]["final"]
    assert go(st, "2027-01-04T15:00:00Z", acct=account())["d"]["kind"] == "today"
    price = st["spx"]["daily"][-1][1]
    assert go(st, "2027-01-04T20:45:00Z", acct=account(), live=price)["d"]["kind"] == "now"
    assert go(st, "2027-01-04T20:45:00Z", acct=account())["d"]["why"] == "live"          # no price near the close
    assert go(st, "2027-01-04T20:55:00Z", acct=account(), live=price, lag=25)["d"]["why"] == "delayed"
    assert go(st, "2027-01-04T15:00:00Z")["d"]["kind"] == "noaccount"


def test_drift_is_not_a_trade_but_a_switch_is():
    s, st = state(); hi, lo = float(s.tail(200).mean()) * 1.02, float(s.tail(200).mean()) * .97
    book = st["now"]["books"]["HALF"]; side = "above" if s.iloc[-1] >= s.tail(200).mean() else "below"
    held = account(book["above"]); at = "2027-01-11T20:45:00Z"
    assert go(st, at, acct=held, live=hi)["d"]["kind"] == "nothing"
    held["held"]["QLD"]["value"] *= 1.35; held["equity"] += held["held"]["QLD"]["value"] * .35 / 1.35       # leveraged fund runs up
    assert go(st, at, acct=held, live=hi)["d"]["kind"] == "nothing"
    d = go(st, at, acct=account(book["above"]), live=lo)["d"]
    assert d["kind"] == "now" and d["target"] == book["below"] and d["orders"][0]["act"] == "Sell" and {o["t"]: o["act"] for o in d["orders"]}["SHY"] == "Buy"
    assert go(st, at, acct=account(book["below"]), live=lo)["d"]["kind"] == "nothing"
    early = go(st, "2027-01-11T16:00:00Z", acct=account(book[side]), live=lo if side == "above" else hi)["d"]
    assert early["kind"] == "nothing" and early["flip"]                        # before 3:40pm a cross is only a heads-up
    st["previous"] = month("2026-12", {"GROWTH": 1.0})
    assert go(st, at, acct=account(st["previous"]["books"]["HALF"]["above"]), live=hi)["d"]["kind"] == "now"


def fill(acct, orders, slip=1.0):
    """The account after the orders fill."""
    a = {"equity": acct["equity"], "cash": acct["cash"], "other": {}, "held": {t: dict(h) for t, h in acct["held"].items()}}
    for o in orders:
        h = a["held"].setdefault(o["t"], {"qty": 0, "value": 0}); sign = 1 if o["act"] == "Buy" else -1
        h["value"] += sign * o["usd"]; h["qty"] += sign * o["usd"] / PRICES[o["t"]]; a["cash"] -= sign * o["usd"] * (slip if sign < 0 else 1)
        if h["value"] < .01:
            del a["held"][o["t"]]
    a["equity"] = a["cash"] + sum(h["value"] for h in a["held"].values())
    return a


@pytest.mark.parametrize("seed", range(12))
def test_orders_match_order_calc_and_leave_no_cash_and_no_loan(seed):
    rng = np.random.default_rng(seed); names = list(PRICES); eq = 20000.0
    w = {str(t): float(x) for t, x in zip(rng.permutation(names)[:6], rng.dirichlet(np.ones(6)))}
    acct = account({str(t): float(x) for t, x in zip(rng.permutation(names)[:5], rng.dirichlet(np.ones(5)) * rng.uniform(.3, 1))}, eq)
    got = {o["t"]: o for o in js("return P.orders(D.w,D.eq,D.held,D.cash)", w=w, eq=eq, held=acct["held"], cash=acct["cash"])}
    want = {o["ticker"]: o for o in build_orders(w, eq * .999, {t: v["value"] for t, v in acct["held"].items()})}
    for t, o in want.items():
        if t in got:
            assert got[t]["act"].upper() == o["action"]
            assert o["action"] == "BUY" or got[t]["usd"] == pytest.approx(-o["delta"], abs=1)
        else:
            assert o["action"] == "HOLD" or o["action"] == "BUY" and o["delta"] < .01 * eq
    after = fill(acct, got.values())
    assert .0005 * eq <= after["cash"] <= .002 * eq                            # all in, nothing borrowed


def test_first_buy_is_fully_invested_and_includes_every_fund():
    s, st = state(); d = go(st, "2027-01-11T20:45:00Z", acct=account(), live=float(s.tail(200).mean()) * 1.02)["d"]
    assert {o["t"] for o in d["orders"]} == set(d["target"]) and 19960 <= sum(o["usd"] for o in d["orders"]) <= 19980
    for o in d["orders"]:
        assert o["usd"] == pytest.approx(d["target"][o["t"]] * 19980, abs=1.5)


def test_a_half_finished_switch_still_asks_for_the_buys():
    s, st = state(); lo = float(s.tail(200).mean()) * .97; at = "2027-01-11T20:45:00Z"; book = st["now"]["books"]["HALF"]
    first = go(st, at, acct=account(book["above"]), live=lo)["d"]["orders"]
    mid = fill(account(book["above"]), [o for o in first if o["act"] == "Sell"], slip=.98)       # sells brought in less than shown
    left = go(st, at, acct=mid, live=lo)["d"]
    assert left["kind"] == "now" and {o["act"] for o in left["orders"]} == {"Buy"} and sum(o["usd"] for o in left["orders"]) <= mid["cash"]
    for i in range(len(left["orders"])):                                       # stop after any number of buys
        part = fill(mid, left["orders"][:i]); assert go(st, at, acct=part, live=lo)["d"]["kind"] == "now"
    done = fill(mid, left["orders"]); assert done["cash"] >= 0 and go(st, at, acct=done, live=lo)["d"]["kind"] == "nothing"


def test_spare_cash_is_invested_without_selling_and_a_loan_is_paid_back():
    s, st = state(); kw = dict(live=float(s.tail(200).mean()) * 1.02); at = "2027-01-11T20:45:00Z"; book = st["now"]["books"]["HALF"]["above"]
    a = account(book); a["held"]["QLD"]["value"] *= 1.3; a["cash"] = 1500.0; a["equity"] = 1500 + sum(h["value"] for h in a["held"].values())
    d = go(st, at, acct=a, **kw)["d"]
    assert d["topup"] and d["kind"] == "now" and {o["act"] for o in d["orders"]} == {"Buy"} and 1400 < sum(o["usd"] for o in d["orders"]) <= 1500
    a["cash"] = -1500.0; a["equity"] -= 3000
    d = go(st, at, acct=a, **kw)["d"]; after = fill(a, d["orders"])
    assert d["kind"] == "now" and after["cash"] >= 0
    a = account(book); a["cash"] = 100.0; a["equity"] += 100                   # small change is left alone
    assert go(st, at, acct=a, **kw)["d"]["kind"] == "nothing"


def test_the_only_loan_is_twenty_percent_in_the_200_week_window():
    s, st = state(); at = "2027-01-12T20:45:00Z"; book = st["now"]["books"]; bars = [["2027-01-11", 2000.0]]; kw = dict(bars=bars, live=2100.0)
    start = account(book["HALF"]["below"]); d = go(st, at, acct=start, **kw)["d"]; after = fill(start, d["orders"])
    assert d["kind"] == "now" and d["loan"] == .2 and .195 < -after["cash"] / after["equity"] <= .2
    for t, w in book["AGG"]["below"].items():
        assert after["held"][t]["value"] / after["equity"] == pytest.approx(1.2 * w, abs=.055)            # the 5-point sell band
    assert go(st, at, acct=after, **kw)["d"]["kind"] == "nothing"

    def moved(x):                                                              # every holding moves by x, the debt does not
        a = json.loads(json.dumps(after))
        for h in a["held"].values():
            h["value"] *= x
        a["equity"] = a["cash"] + sum(h["value"] for h in a["held"].values()); return a
    assert go(st, at, acct=moved(.9), **kw)["d"]["kind"] == "nothing" == go(st, at, acct=moved(1.1), **kw)["d"]["kind"]
    low, high = moved(.8), moved(1.3)
    for a, side in ((low, "Sell"), (high, "Buy")):
        o = go(st, at, acct=a, **kw)["d"]; b = fill(a, o["orders"])
        assert o["kind"] == "now" and side in {q["act"] for q in o["orders"]} and .19 < -b["cash"] / b["equity"] <= .2005
    st["spx"]["sessions_since_touch"] = 400                                    # the window is over: repay it all
    hi = float(s.tail(200).mean()) * 1.02; end = go(st, at, acct=after, bars=[["2027-01-11", hi]], live=hi)["d"]; paid = fill(after, end["orders"])
    assert end["loan"] == 0 and end["kind"] == "now" and 0 <= paid["cash"] <= .002 * paid["equity"]


@pytest.mark.parametrize("quad", ["GROWTH", "REFLATION", "STAGFLATION", "DEFLATION"])
def test_the_switch_at_the_line_is_complete_in_every_regime(quad):
    s, st = state(); st["now"] = month("2027-01", {quad: 1.0}); b = st["now"]["books"]; at = "2027-01-12T20:45:00Z"
    for side, live in (("below", 2100.0), ("above", float(s.tail(200).mean()) * 1.02)):
        a = account(b["HALF"][side] ); kw = dict(bars=[["2027-01-11", 2000.0]], live=live); d = go(st, at, acct=a, **kw)["d"]; z = fill(a, d["orders"])
        assert .195 < -z["cash"] / z["equity"] <= .2 and go(st, at, acct=z, **kw)["d"]["kind"] == "nothing"
        for t, h in z["held"].items():
            assert h["value"] / z["equity"] == pytest.approx(1.2 * b["AGG"][side].get(t, 0), abs=.065)


def test_other_holdings_are_left_alone():
    s, st = state(); book = st["now"]["books"]["HALF"]["above"]; a = account(book); a["other"] = {"PL": {"qty": 10, "value": 1000.0}}; a["equity"] += 1000
    d = go(st, "2027-01-11T20:45:00Z", acct=a, live=float(s.tail(200).mean()) * 1.02)["d"]
    assert d["kind"] == "nothing" and d["equity"] == pytest.approx(20000) and all(o["t"] != "PL" for o in d["orders"])


def test_calendar_and_early_close():
    r = js("""return {early:P.clock(Date.parse('2027-11-26T17:45:00Z')).check, noon:P.clock(Date.parse('2027-11-24T17:45:00Z')).check, shut:P.trading('2027-03-26'),
      next:P.nextDay('2026-12-31'), end:P.monthEnd('2027-01-04'), may:P.monthEnd('2027-05-03'), dec:P.monthEnd('2027-12-01'), summer:P.clock(Date.parse('2027-07-06T19:45:00Z')).check}""")
    assert r == {"early": True, "noon": False, "shut": False, "next": "2027-01-04", "end": "2027-01-29", "may": "2027-05-28", "dec": "2027-12-31", "summer": True}
