"""Parallel paper log: the swing plan's signals held in SOXL (TESTS.md entry 121).

A SEPARATE paper strategy beside the live swing paper account (entry 79). It takes
every signal, entry date and exit date from paper/swing_trades.csv unchanged, and
records what holding SOXL (3x semiconductors) over the same closes would have
returned instead of the 3x SPY / 3x QQQ the live plan holds. Nothing here trades,
and nothing here writes paper/swing_trades.csv or the rotation ledger.

  * starts with swing trade 3 (entered 2026-12-15): the investor adopted it as a
    parallel strategy on 2026-12-17
  * two slots of 50%, as the live plan; 9 bp a side on SOXL (small-account cost)
  * a row is appended to paper/swing_soxl_trades.csv only when the live trade
    closes, so the file is append-only; open trades are marked in the summary

    python3 -m src.portfolio.swing_soxl_logger            # append newly closed trades
    python3 -m src.portfolio.swing_soxl_logger --summary  # summary only
"""

from __future__ import annotations

import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from src.data.yahoo import fetch_yahoo_daily
from src.portfolio.swing_logger import SLOTS, TRADES_PATH, load_trades

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / "paper" / "swing_soxl_trades.csv"
FUND = "SOXL"
COST = 9 / 1e4
FIRST_TRADE = 3
FIELDS = ["trade_id", "signal", "entry_date", "exit_date", "days", "exit_reason", "soxl_entry", "soxl_exit",
          "ret_soxl", "ret_live_3x", "logged_utc"]


def logged_ids(path: Path = PATH) -> set[int]:
    if not path.exists():
        return set()
    with path.open() as fh:
        return {int(r["trade_id"]) for r in csv.DictReader(fh)}


def soxl_return(px: pd.Series, entry: str, exit_: str | None) -> tuple[float, float, float]:
    a = float(px.loc[:pd.Timestamp(entry)].iloc[-1])
    b = float(px.loc[:pd.Timestamp(exit_)].iloc[-1]) if exit_ else float(px.iloc[-1])
    return a, b, b / a - 1 - 2 * COST


def run() -> list[dict]:
    trades = [t for t in load_trades(TRADES_PATH) if int(t["trade_id"]) >= FIRST_TRADE]
    done = logged_ids()
    todo = [t for t in trades if t.get("exit_date") and int(t["trade_id"]) not in done]
    if not todo:
        return []
    px = fetch_yahoo_daily(FUND, rng="1y")
    new = []
    for t in todo:
        if pd.Timestamp(t["exit_date"]) > px.index[-1]:
            continue                                   # SOXL bar for the exit date not in yet
        a, b, r = soxl_return(px, t["entry_date"], t["exit_date"])
        new.append({"trade_id": t["trade_id"], "signal": t["symbol"], "entry_date": t["entry_date"],
                    "exit_date": t["exit_date"], "days": t["days"], "exit_reason": t["exit_reason"],
                    "soxl_entry": round(a, 4), "soxl_exit": round(b, 4), "ret_soxl": round(r, 5),
                    "ret_live_3x": t["ret_3x"],
                    "logged_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")})
    if new:
        exists = PATH.exists()
        PATH.parent.mkdir(parents=True, exist_ok=True)
        with PATH.open("a", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS)
            if not exists:
                w.writeheader()
            w.writerows(new)
    return new


def summary() -> str:
    rows = []
    if PATH.exists():
        with PATH.open() as fh:
            rows = list(csv.DictReader(fh))
    eq_s = eq_l = 1.0
    for r in rows:
        eq_s *= 1 + float(r["ret_soxl"]) / SLOTS
        eq_l *= 1 + float(r["ret_live_3x"]) / SLOTS
    lines = [f"SOXL parallel strategy: {len(rows)} closed trades; account {eq_s - 1:+.2%} vs live 3x {eq_l - 1:+.2%} "
             "over the same trades (excludes T-bill interest on idle cash)"]
    open_ = [t for t in load_trades(TRADES_PATH) if int(t["trade_id"]) >= FIRST_TRADE and not t.get("exit_date")]
    if open_:
        px = fetch_yahoo_daily(FUND, rng="1y")
        for t in open_:
            a, b, r = soxl_return(px, t["entry_date"], None)
            lines.append(f"  open: {t['symbol']} signal since {t['entry_date']}: SOXL {a:.2f} -> {b:.2f}, {r:+.2%} if closed now")
    return "\n".join(lines)


if __name__ == "__main__":
    if "--summary" not in sys.argv:
        for r in run():
            print(f"logged trade {r['trade_id']} ({r['signal']} signal): SOXL {float(r['ret_soxl']):+.2%} vs live 3x {float(r['ret_live_3x']):+.2%}")
    print(summary())
