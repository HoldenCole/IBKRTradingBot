"""Turn the latest ledger row into a shopping list for a given account size.

The matrix outputs percent weights, so the system scales to any equity:
dollar target = weight x account value. This CLI does that multiplication
and adds share quantities from the latest close, so a monthly rotation or
contribution deploy is copy-paste instead of mental math.

Usage:
    python -m src.portfolio.order_calc --tier VAGG --equity 11000
    python -m src.portfolio.order_calc --tier VAGG --equity 12500 \
        --held TQQQ=3300 --held ERX=3465 --held GDX=1733 --held DBC=2503

With --held positions (current market value per ticker), the output is the
DELTA to trade per ticker (contribution-first rebalancing: positive = buy,
negative = sell only if drift exceeds the 5pp band).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.data.yahoo import fetch_yahoo_daily
from src.portfolio import daily_guard
from src.portfolio.paper_logger import LEDGER_PATH, current_allocations, load_ledger
from src.regime.quadrant import Quadrant

DRIFT_BAND = 0.05  # sell-to-rebalance only beyond this (DEPLOYMENT.md)
UNFUNDED = 0.01    # sells inside the band are made after all when the buys are short by more than this


def latest_allocations(path: Path = LEDGER_PATH) -> tuple[str, str, dict]:
    month, quadrant, allocs, restated = current_allocations(path)
    if restated:
        print(f"(allocations restated under the current matrix from the {month} signals)")
    return month, quadrant, allocs


def build_orders(
    weights: dict[str, float],
    equity: float,
    held: dict[str, float] | None = None,
) -> list[dict]:
    held = held or {}
    orders = []
    for ticker in sorted(set(weights) | set(held), key=lambda t: -weights.get(t, 0.0)):
        target = round(weights.get(ticker, 0.0) * equity, 2)
        current = held.get(ticker, 0.0)
        delta = round(target - current, 2)
        drift = (current - target) / equity if equity else 0.0
        action = "BUY" if delta > 0 else "SELL" if delta < 0 else "HOLD"
        # inside the band, never sell — contribution-first rebalancing
        if action == "SELL" and abs(drift) < DRIFT_BAND and weights.get(ticker, 0.0) > 0:
            action, delta = "HOLD", 0.0
        orders.append(
            {"ticker": ticker, "weight": weights.get(ticker, 0.0),
             "target": target, "current": current, "delta": delta, "action": action}
        )
    # A switch can take 3-4 points out of every holding (VAGG's daily guard in Reflation).
    # Each sell is then inside the band, but without them the buys have no money behind them.
    short = sum(o["delta"] for o in orders) - max(equity - sum(held.values()), 0.0)
    if short > UNFUNDED * equity:
        for o in orders:
            if o["action"] == "HOLD" and o["current"] > o["target"]:
                o["action"], o["delta"] = "SELL", round(o["target"] - o["current"], 2)
    return orders


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tier", required=True, choices=["CONS", "MOD", "AGG", "VAGG"])
    ap.add_argument("--equity", type=float, required=True,
                    help="total account value in dollars (cash + positions)")
    ap.add_argument("--held", action="append", default=[], metavar="TICKER=DOLLARS",
                    help="current market value of a held position; repeatable")
    ap.add_argument("--no-prices", action="store_true",
                    help="skip price fetch (dollar amounts only)")
    args = ap.parse_args()

    held = {}
    for spec in args.held:
        ticker, _, val = spec.partition("=")
        held[ticker.upper()] = float(val)

    month, quadrant, allocs = latest_allocations()
    weights = allocs[args.tier]
    if daily_guard.applies(args.tier, Quadrant[quadrant]):
        try:
            reading = daily_guard.fetch()
        except daily_guard.GuardUnavailable as exc:
            raise SystemExit(f"{args.tier} needs the 200-day check and it is unavailable: {exc}")
        print(reading)
        weights = daily_guard.book(args.tier, Quadrant[quadrant], weights, reading.inside,
                                  daily_guard.row_bond_trend(load_ledger().iloc[-1]))
    orders = build_orders(weights, args.equity, held)

    print(f"{month} · {quadrant} · {args.tier} · equity ${args.equity:,.2f}")
    for o in orders:
        line = (f"  {o['action']:<4} {o['ticker']:<5} target {o['weight']:>6.2%}"
                f" = ${o['target']:>10,.2f}")
        if held:
            line += f"  (held ${o['current']:>10,.2f}, trade ${o['delta']:>+10,.2f})"
        if not args.no_prices and o["action"] != "HOLD":
            try:
                px = float(fetch_yahoo_daily(o["ticker"], rng="1mo").iloc[-1])
                line += f"  ~{abs(o['delta']) / px:.4f} sh @ ${px:,.2f}"
            except Exception:
                line += "  (price unavailable — use dollar amount)"
        print(line)
    invested = sum(o["target"] for o in orders)
    print(f"  cash remainder: ${args.equity - invested:,.2f}")


if __name__ == "__main__":
    main()
