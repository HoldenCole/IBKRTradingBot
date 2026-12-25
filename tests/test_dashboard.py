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
const s=P.signals(D.state,D.bars||[],live,c); return {c,s,d:P.decide(D.state,s,D.acct,D.prices||{},c)}"""
PRICES = dict(QLD=90, QQQ=640, TLT=85, IEF=95, GLD=380, GDX=80, TMF=35, XLP=80, SCO=15, SHY=82, SPY=740, ERY=20)


def account(book=None, equity=20000.0, **other):
    held = {t: {"qty": w * equity / PRICES[t], "value": w * equity} for t, w in (book or {}).items()}
    return {"equity": equity, "cash": equity - sum(h["value"] for h in held.values()), "held": held, "other": other}


def go(st, at, **kw):
    return js(RUN, state=st, at=at, prices=PRICES, **kw)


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


@pytest.mark.parametrize("seed", range(6))
def test_orders_match_order_calc_and_never_overspend(seed):
    rng = np.random.default_rng(seed); names = list(PRICES)
    w = dict(zip(rng.permutation(names)[:6], rng.dirichlet(np.ones(6)))); h = dict(zip(rng.permutation(names)[:5], rng.dirichlet(np.ones(5)) * rng.uniform(.3, 1)))
    eq = 20000.0; acct = account({t: float(x) for t, x in h.items()}, eq); w = {str(t): float(x) for t, x in w.items()}
    out = js("return P.orders(D.w,D.eq,D.held,D.cash,D.prices)", w=w, eq=eq, held=acct["held"], cash=acct["cash"], prices=PRICES)
    want = {o["ticker"]: o for o in build_orders(w, eq * .995, {t: v["value"] for t, v in acct["held"].items()})}
    got = {o["t"]: o for o in out["list"]}; cash = acct["cash"]
    for t, o in got.items():
        assert o["act"].upper() == want[t]["action"]
        cash += o["shares"] * PRICES[t] * (1 if o["act"] == "Sell" else -1)
        if o["act"] == "Sell":
            assert o["shares"] <= acct["held"][t]["qty"] + 1e-6
    assert cash >= -1e-6
    for t, o in want.items():
        assert o["action"] == "HOLD" or t in got or abs(o["delta"]) < PRICES[t]


def test_other_holdings_are_left_alone():
    s, st = state(); book = st["now"]["books"]["HALF"]["above"]; a = account(book); a["other"] = {"PL": {"qty": 10, "value": 1000.0}}; a["equity"] += 1000
    d = go(st, "2027-01-11T20:45:00Z", acct=a, live=float(s.tail(200).mean()) * 1.02)["d"]
    assert d["kind"] == "nothing" and d["equity"] == pytest.approx(20000) and all(o["t"] != "PL" for o in d["orders"])


def test_a_slice_smaller_than_one_share_is_not_a_missing_trade():
    s, st = state(); a = account(st["now"]["books"]["HALF"]["above"]); spy = a["held"].pop("SPY"); a["cash"] += spy["value"]
    a["held"]["QLD"]["value"] *= 1.2; a["equity"] += a["held"]["QLD"]["value"] / 6
    kw = dict(acct=a, live=float(s.tail(200).mean()) * 1.02)
    assert spy["value"] < PRICES["SPY"] and go(st, "2027-01-11T20:45:00Z", **kw)["d"]["kind"] == "nothing"
    tlt = a["held"].pop("TLT"); a["cash"] += tlt["value"]                      # a real gap still counts
    assert go(st, "2027-01-11T20:45:00Z", **kw)["d"]["kind"] == "now"


def test_calendar_and_early_close():
    r = js("""return {early:P.clock(Date.parse('2027-11-26T17:45:00Z')).check, noon:P.clock(Date.parse('2027-11-24T17:45:00Z')).check, shut:P.trading('2027-03-26'),
      next:P.nextDay('2026-12-31'), end:P.monthEnd('2027-01-04'), may:P.monthEnd('2027-05-03'), dec:P.monthEnd('2027-12-01'), summer:P.clock(Date.parse('2027-07-06T19:45:00Z')).check}""")
    assert r == {"early": True, "noon": False, "shut": False, "next": "2027-01-04", "end": "2027-01-29", "may": "2027-05-28", "dec": "2027-12-31", "summer": True}
