"""Paper log of the 200-day sell trigger on a 3x S&P 500 fund (TESTS.md entry 129).

Holds UPRO while the S&P 500 closes at or above its 200-day average; goes to cash at
the close that falls below it. Judged alone and as half of an account whose other half
is the swing plan. Nothing here trades, and nothing here writes any other log.

  * starts at the close of 2026-12-22, in whatever state that close gives
  * the position for a day is set by the previous close; 9 bp for each switch
  * one row a session in paper/trend_daily.csv, append-only and idempotent; missed
    sessions are filled in order
  * interest on cash is left out, as in the swing logs

    python3 -m src.portfolio.trend_logger            # log new sessions, print the reading
    python3 -m src.portfolio.trend_logger --summary  # reading only
"""

from __future__ import annotations

import csv
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from src.data.yahoo import fetch_yahoo_daily
from src.portfolio.swing_logger import SLOTS, TRADES_PATH, load_trades

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / "paper" / "trend_daily.csv"
START = "2026-12-22"
COST = 9 / 1e4
WINDOW = 200
WATCH = {"nasdaq": "^NDX", "chips": "^SOX"}           # shown for information, never held
FIELDS = ["date", "spx", "sma200", "gap", "state", "action", "upro", "ret_day", "account", "nasdaq_gap", "chips_gap", "logged_utc"]


def gap(px: pd.Series) -> pd.Series:
    return px / px.rolling(WINDOW).mean() - 1


def closed_only(px: pd.Series, now: datetime | None = None) -> pd.Series:
    """Drop today's bar while the New York session is still running."""
    now = now or datetime.now(ZoneInfo("America/New_York"))
    today = pd.Timestamp(now.date())
    return px[px.index < today] if (now.hour, now.minute) < (16, 5) else px[px.index <= today]


def load(path: Path = PATH) -> list[dict]:
    if not path.exists():
        return []
    with path.open() as fh:
        return list(csv.DictReader(fh))


def new_rows(spx: pd.Series, upro: pd.Series, watch: dict[str, pd.Series], logged: list[dict], now: str = "") -> list[dict]:
    """Rows for every session after the last logged one that both the index and the fund have."""
    g = gap(spx).dropna()
    last = logged[-1]["date"] if logged else None
    days = [d for d in g.index if d in upro.index and (str(d.date()) > last if last else str(d.date()) >= START)]
    acct = float(logged[-1]["account"]) if logged else 1.0
    held = logged[-1]["state"] == "IN" if logged else False
    prev = float(logged[-1]["upro"]) if logged else None
    if logged and pd.Timestamp(last) in upro.index:
        prev = float(upro[pd.Timestamp(last)])             # same fetch, so a later dividend cannot distort the return
    out = []
    for d in days:
        want = bool(g[d] >= 0)
        r = float(upro[d]) / prev - 1 if held and prev else 0.0
        if want != held:
            r -= COST
        acct *= 1 + r
        w = {k: (round(float(gap(s).get(d)), 4) if d in s.index else "") for k, s in watch.items()}
        out.append({"date": str(d.date()), "spx": round(float(spx[d]), 2), "sma200": round(float(spx[d] / (1 + g[d])), 2), "gap": round(float(g[d]), 5),
                    "state": "IN" if want else "OUT", "action": "" if want == held else "BUY" if want else "SELL", "upro": round(float(upro[d]), 4),
                    "ret_day": round(r, 6), "account": round(acct, 6), "nasdaq_gap": w["nasdaq"], "chips_gap": w["chips"], "logged_utc": now})
        held, prev = want, float(upro[d])
    return out


def swing_growth(trades: list[dict]) -> float:
    eq = 1.0
    for t in trades:
        if t.get("exit_date") and t["entry_date"] >= START:
            eq *= 1 + float(t["ret_3x"]) / SLOTS
    return eq


def reading(rows: list[dict], trades: list[dict]) -> str:
    if not rows:
        return "Sell trigger: nothing logged yet"
    r = rows[-1]; g = float(r["gap"])
    where = "IN the 3x S&P 500 fund" if r["state"] == "IN" else "OUT, in cash"
    since = next((x["date"] for x in reversed(rows) if x["action"]), None)
    other = ", ".join(f"{k.title()} {float(r[k + '_gap']):+.1%}" for k in WATCH if r[f"{k}_gap"] not in ("", None))
    flip = {"BUY": "*** BUY today: back above the 200-day average. ", "SELL": "*** SELL today: closed below the 200-day average. "}.get(r["action"], "")
    s = swing_growth(trades)
    return (f"{flip}Sell trigger {r['date']}: {where}{f' since {since}' if since else ''}. S&P 500 {float(r['spx']):,.0f}, {g:+.1%} from its 200-day average ({float(r['sma200']):,.0f}). {other} from theirs.\n"
            f"Paper since {rows[0]['date']}: trend {float(r['account']) - 1:+.2%}, swing plan 3x {s - 1:+.2%} (closed trades), half and half {(float(r['account']) + s) / 2 - 1:+.2%} (not rebalanced)")


def main() -> None:
    rows = load()
    if "--summary" not in sys.argv:
        px = {s: closed_only(fetch_yahoo_daily(s, rng="2y")) for s in ("^GSPC", "UPRO", *WATCH.values())}
        new = new_rows(px["^GSPC"], px["UPRO"], {k: px[s] for k, s in WATCH.items()}, rows, datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"))
        if new:
            exists = PATH.exists()
            with PATH.open("a", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=FIELDS)
                if not exists:
                    w.writeheader()
                w.writerows(new)
            rows = load()
    print(reading(rows, load_trades(TRADES_PATH)))


if __name__ == "__main__":
    main()
