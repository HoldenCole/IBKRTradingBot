"""Entry 133 — the smallest bill slice that keeps CONS plus the 200-day trigger within a 10% worst fall and 8% or more a year.

    python3 -m research.cons_target

It was run on the v9 cells (commit 53e6189). From v10 the CONS cells already hold the slice, so 100% here is the
adopted version and the other rows would add a second slice.
"""
from research.cons_guard import *  # noqa: F401,F403
from research.cons_guard import more, np, pd, run, setup, show, stats, trig
from research.swing.data import fetch_ohlc


def mix(e, z):
    """Every book, the defensive one included, scaled to z with the rest in short Treasuries or bills."""
    safe = "CASH" if "CASH" in e["rets"] else "SHY"

    def m(w):
        o = {a: x * z for a, x in w.items()}; o[safe] = o.get(safe, 0) + 1 - z; return o
    return {s: (l, m(w)) for s, (l, w) in e["act"].items()}, {k: {s: (l, m(w)) for s, (l, w) in v.items()} for k, v in e["alt"].items()}


if __name__ == "__main__":
    era = setup(); era["2007-2026"]["c"] = fetch_ohlc("^GSPC", "2005-01-01")["close"]       # the same price-only index in both eras, as the live check uses
    for z in (1.0, .95, .9, .85, .8):
        for lag in (0, 1):
            t = [run(e["rets"], *mix(e, z), trig(e["c"], "P"), "DEF", lag)[0] for e in era.values()]
            print(f"{z:.0%} {'one day late' if lag else 'at the close'}: " + " | ".join(show(more(x)) for x in t))
        t = [run(e["rets"], *mix(e, z))[0] for e in era.values()]; print(f"{z:.0%} no trigger  : " + " | ".join(show(more(x)) for x in t))
    for n in (150, 175, 225, 250):
        print(f"90% with a {n}-day average: " + " | ".join(f"{stats(x)['CAGR']:+.1%} / {stats(x)['maxDD']:.1%}" for x in (run(e["rets"], *mix(e, .9), trig(e["c"], "P", n), "DEF")[0] for e in era.values())))
