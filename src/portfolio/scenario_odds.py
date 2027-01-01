"""Odds of each S&P 500 scenario from the month-end quadrant balances (TESTS.md entry 163).

INFORMATION ONLY. None of the readings passed the pre-registered test, so nothing here feeds the matrix, an order or the
choice of portfolio. The odds are plain counts of past months in the same state, frozen in scenario_odds.json.

    python3 -m src.portfolio.scenario_odds            # last completed month, against the month before
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd

from src.portfolio.trend_cycle import index_states

TABLE = json.loads(Path(__file__).with_suffix(".json").read_text())
MIN_MONTHS = 30      # a state seen less often than this falls back to how many monthly readings are above zero
YEAR = ("steady rise", "rise with a 10% drop", "going nowhere", "bear market")
MONTH = ("up 2% or more", "flat", "down 2% or more")


def month_ends(close: pd.Series, today: date) -> list[pd.Timestamp]:
    """Last session of each completed month."""
    done = close[close.index < pd.Timestamp(today).to_period("M").start_time]
    return list(done.groupby(done.index.to_period("M")).tail(1).index)


def reading(close: pd.Series, asof: pd.Timestamp) -> dict:
    """The state at a month end and the odds past months in that state had."""
    st = index_states(close.loc[:asof]); mc, mt, wc, wt = (st[tf][m] for tf in ("M", "W") for m in ("cycle", "trend"))
    if None in (mc, mt, wc, wt):
        raise ValueError(f"not enough history for the quadrant balances at {asof.date()}")
    pair = f"{mc.quadrant}{mt.quadrant}"; row = TABLE["year"]["pair"].get(pair); used = "both monthly readings"
    if row is None or row["n"] < MIN_MONTHS:
        row, used = TABLE["year"]["above_zero"][str(sum(q.quadrant in (2, 3) for q in (mc, mt)))], "monthly readings above zero (this exact pair is too rare)"
    return {"asof": asof.date().isoformat(), "monthly": (mc.code, mt.code), "weekly": (wc.code, wt.code), "year": row, "year_from": used,
            "month_cycle": TABLE["month"]["cycle"][str(wc.quadrant)], "month_trend": TABLE["month"]["trend"][str(wt.quadrant)]}


def text(now: dict, before: dict | None = None) -> str:
    base, base_m, y = TABLE["year"]["all"], TABLE["month"]["all"], now["year"]; pc = lambda v: f"{v:.0%}"
    out = [f"Scenario odds from the quadrant balances, S&P 500, month end {now['asof']} (information only, entry 163)",
           f"monthly cycle {now['monthly'][0]}, trend {now['monthly'][1]}; weekly cycle {now['weekly'][0]}, trend {now['weekly'][1]}",
           f"Next 12 months, from {now['year_from']}: {y['n']} months since 1930",
           f"{'':34s}{'now':>8s}{'a month ago':>14s}{'all months':>13s}"]
    for i, s in enumerate(YEAR):
        out.append(f"  {s:32s}{pc(y['odds'][i]):>8s}{pc(before['year']['odds'][i]) if before else '-':>14s}{pc(base['odds'][i]):>13s}")
    out.append(f"  {'a 20% fall at some point':32s}{pc(y['fall']):>8s}{pc(before['year']['fall']) if before else '-':>14s}{pc(base['fall']):>13s}")
    out.append(f"  {'middle result':32s}{y['middle']:>+8.1%}{before['year']['middle'] if before else float('nan'):>+14.1%}{base['middle']:>+13.1%}")
    out += ["Next month", f"{'':34s}{'cycle':>8s}{'trend':>14s}{'all months':>13s}"]
    out += [f"  {s:32s}{pc(now['month_cycle']['odds'][i]):>8s}{pc(now['month_trend']['odds'][i]):>14s}{pc(base_m['odds'][i]):>13s}" for i, s in enumerate(MONTH)]
    return "\n".join(out)


def main() -> None:
    from src.portfolio.trend_cycle import fetch_close

    close = fetch_close("^GSPC", rng="10y"); ends = month_ends(close, date.today())
    print(text(reading(close, ends[-1]), reading(close, ends[-2])))


if __name__ == "__main__":
    main()
