"""How far the S&P 500 is from its 200-week average, and the 20-session warning. Information only, never an order.

  line      average of the last 200 weekly closes, the running week counted at the latest close
  reached   a close at or under the line. The 2027 plan: half Aggressive half Moderate goes all Aggressive there, with a
            margin loan of 20% of equity, until 252 sessions after the last such close (TESTS.md entries 168, 171, 172)
  warning   20 closes in a row under the 200-day average (entry 170: the line followed within a year 60% of the time
            against 26% on any day; trading on it did not help)

    python3 -m src.portfolio.long_line
"""
from __future__ import annotations

import pandas as pd

from src.data.yahoo import fetch_yahoo_daily
from src.portfolio.trend_logger import closed_only

WEEKS, HOLD, WARN = 200, 252, 20


def week_line(close: pd.Series) -> pd.Series:
    """The 200-week average as it stood at each close."""
    week = close.index.to_period("W-FRI")
    before = close.groupby(week).last().rolling(WEEKS - 1).sum().shift(1)
    return (pd.Series(week.map(before).astype(float), index=close.index) + close) / WEEKS


def reading(close: pd.Series) -> dict:
    line = week_line(close)
    if pd.isna(line.iloc[-1]):
        raise ValueError("fewer than 200 weeks of closes")
    low = close <= line
    since = int((~low[::-1]).cumprod().sum())                      # sessions since the last close at or under the line
    under = close < close.rolling(200).mean()
    return {"date": close.index[-1].date().isoformat(), "close": float(close.iloc[-1]), "line": float(line.iloc[-1]),
            "gap": float(line.iloc[-1] / close.iloc[-1] - 1), "reached": bool(low.iloc[-1]),
            "since": since if low.any() else None, "in_window": bool(low.any() and since < HOLD),
            "days_under": int(under[::-1].cumprod().sum()), "warning": bool(under.iloc[-WARN:].all())}


def text(r: dict) -> str:
    if r["reached"]:
        head = f"200-WEEK LINE REACHED: S&P 500 {r['close']:,.0f} is at or under {r['line']:,.0f}. The plan: 100% Aggressive with a margin loan of 20% of the account, next session."
    else:
        head = f"200-week average {r['line']:,.0f}: a {-r['gap']:.0%} fall from here (S&P 500 {r['close']:,.0f})."
        if r["in_window"]:
            head += f" Last close at or under it was {r['since']} sessions ago; the window lasts {HOLD}: 100% Aggressive with a 20% loan, reset when it leaves 17 to 25%."
    n = r["days_under"]
    tail = "ON" if r["warning"] else "off"
    return f"{head} 20-day warning {tail}: {n} close{'' if n == 1 else 's'} in a row under the 200-day average."


def main() -> None:
    r = reading(closed_only(fetch_yahoo_daily("^GSPC", "10y").dropna()))
    print(f"{r['date']}  {text(r)}")


if __name__ == "__main__":
    main()
