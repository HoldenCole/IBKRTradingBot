"""A fixed list of S&P 500 events checked against history since 1928 (TESTS.md entry 130).

The definitions and labels were written down before any result (research/history/PREREGISTRATION_130.md),
so a striking number has to beat random days from similar markets before it is called anything.
Information only: nothing here trades.

    python3 -m src.report.history_check          # events that started at the latest close
    python3 -m src.report.history_check --all    # the whole table
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

GAP = 63
HORIZONS = (5, 21, 63, 252)
DRAWS = 4000
MIN_CASES = 12


def _run_length(flag: pd.Series) -> pd.Series:
    """Consecutive True days ending on each day."""
    f = flag.astype(int)
    return f.groupby((f == 0).cumsum()).cumsum()


def _sma(c, n):
    return c.rolling(n).mean()


def rally(c, x, days=4):
    return (c / c.shift(days) - 1 >= x) & (c < _sma(c, 200))


def _side(c, n, below):
    s = _sma(c, 200); under = (c < s) & s.notna(); over = (c >= s) & s.notna()
    return under & (_run_length(over).shift(1) >= n) if below else over & (_run_length(under).shift(1) >= n)


def _cross(c, p, below):
    f, s = _sma(c, p[0]), _sma(c, p[1]); ok = s.shift(1).notna()
    return ok & ((f < s) & (f.shift(1) >= s.shift(1)) if below else (f >= s) & (f.shift(1) < s.shift(1)))


def _fall(c, x):
    b = c / c.rolling(252).max() - 1 <= -x
    return b & ~b.shift(1, fill_value=False)


def _new_high(c, n):
    h = (c >= c.rolling(252).max()) & c.rolling(252).max().notna()
    return h & (_run_length(~h).shift(1) >= n)


EVENTS = {
    "E1": ("up 6%+ in four days, still below the 200-day average", rally, (0.06, 0.05, 0.07)),
    "E2": ("up 3%+ in one day", lambda c, x: c.pct_change() >= x, (0.03, 0.025, 0.04)),
    "E3": ("down 3%+ in one day", lambda c, x: c.pct_change() <= -x, (0.03, 0.025, 0.04)),
    "E4": ("down 6%+ in five days", lambda c, x: c / c.shift(5) - 1 <= -x, (0.06, 0.05, 0.08)),
    "E5": ("first close below the 200-day average after 60+ days above", lambda c, n: _side(c, n, True), (60, 40, 90)),
    "E6": ("first close above the 200-day average after 60+ days below", lambda c, n: _side(c, n, False), (60, 40, 90)),
    "E7": ("50-day average crosses below the 200-day", lambda c, p: _cross(c, p, True), ((50, 200), (40, 180), (60, 220))),
    "E8": ("50-day average crosses above the 200-day", lambda c, p: _cross(c, p, False), ((50, 200), (40, 180), (60, 220))),
    "E9": ("first close 10%+ below the 252-day high", _fall, (0.10, 0.08, 0.12)),
    "E10": ("first close 20%+ below the 252-day high", _fall, (0.20, 0.17, 0.23)),
    "E11": ("first 252-day high in 120+ sessions", _new_high, (120, 90, 180)),
    "E12": ("six down closes in a row", lambda c, n: _run_length(c < c.shift(1)) >= n, (6, 5, 7)),
}


def starts(flag: pd.Series, gap: int = GAP) -> np.ndarray:
    """Positions of the first day of each separate event."""
    out: list[int] = []
    for i in np.flatnonzero(flag.fillna(False).values):
        if not out or i - out[-1] > gap:
            out.append(int(i))
    return np.array(out, int)


def forward(c: pd.Series, h: int) -> np.ndarray:
    return (c.shift(-h) / c - 1).values


def strata(c: pd.Series) -> np.ndarray:
    """Quarter-century and side of the 200-day average; -1 where there is no average yet."""
    s = _sma(c, 200)
    return np.where(s.isna(), -1, (c.index.year // 25) * 2 + (c >= s).astype(int))


def control(c: pd.Series, pos: np.ndarray, h: int, draws: int = DRAWS, seed: int = 0) -> np.ndarray:
    """Average forward return of randomly drawn days that match each case."""
    f, g, rng = forward(c, h), strata(c), np.random.default_rng(seed)
    tot = np.zeros(draws)
    for k, n in zip(*np.unique(g[pos], return_counts=True)):
        pool = f[(g == k) & ~np.isnan(f)]
        tot += rng.choice(pool, (draws, n)).sum(axis=1)
    return tot / len(pos)


def study(c: pd.Series, flag: pd.Series, draws: int = DRAWS) -> dict:
    p0 = starts(flag); p0 = p0[strata(c)[p0] >= 0]
    out = {"dates": c.index[p0], "n": {}, "mean": {}, "median": {}, "up": {}, "base": {}}
    for h in HORIZONS:
        f = forward(c, h); p = p0[~np.isnan(f[p0])]; x = f[p]
        out["n"][h] = len(p)
        if not len(p):
            continue
        r = control(c, p, h, draws)
        out["mean"][h], out["median"][h], out["up"][h], out["base"][h] = x.mean(), np.median(x), (x > 0).mean(), r.mean()
        if h == 63:
            out["p"] = min(1.0, 2 * min((r >= x.mean()).mean(), (r <= x.mean()).mean()) + 1 / draws)
            e = x - np.array([f[(strata(c) == k) & ~np.isnan(f)].mean() for k in strata(c)[p]]); y = c.index[p].year
            out["halves"] = (e[y < 1975].mean() if (y < 1975).any() else np.nan, e[y >= 1975].mean() if (y >= 1975).any() else np.nan)
            out["excess"] = x.mean() - r.mean()
    return out


def table(c: pd.Series, draws: int = DRAWS) -> dict:
    """Every event with its label; the correction covers the whole list."""
    res = {}
    for k, (name, fn, (x, lo, hi)) in EVENTS.items():
        s = study(c, fn(c, x), draws); s["name"] = name
        s["near"] = tuple(study(c, fn(c, v), 400).get("excess", np.nan) for v in (lo, hi)); res[k] = s
    order = sorted(res, key=lambda k: res[k].get("p", 1.0)); worst = 0.0
    for i, k in enumerate(order):
        worst = max(worst, min(1.0, res[k].get("p", 1.0) * (len(order) - i))); res[k]["holm"] = worst
    for s in res.values():
        same = all(np.sign(v) == np.sign(s.get("excess", np.nan)) for v in (*s.get("halves", (np.nan,)), *s["near"]))
        s["label"] = ("TOO FEW" if s["n"][63] < MIN_CASES else "REAL DIFFERENCE" if same and s["holm"] < 0.05 else
                      "HINT" if same and s["p"] < 0.10 else "ORDINARY")
    return res


def line(k: str, s: dict) -> str:
    h = lambda n: f"{s['mean'][n]:+.1%} (median {s['median'][n]:+.1%}, up {s['up'][n]:.0%}, similar days {s['base'][n]:+.1%})" if s["n"][n] else "none"
    return f"{k} {s['name']}: {s['n'][63]} cases since 1928; next 5 days {h(5)}; next month {h(21)}; next 90 days {h(63)}; next year {h(252)}: {s['label']}"


def started(c: pd.Series) -> list[str]:
    """Events whose first day is the latest close."""
    return [k for k, (_, fn, (x, _, _)) in EVENTS.items() if len(p := starts(fn(c, x))) and p[-1] == len(c) - 1]


def prices() -> pd.Series:
    from research.swing.data import fetch_ohlc
    from src.portfolio.trend_logger import closed_only
    return closed_only(fetch_ohlc("^GSPC", "1927-12-01")["close"])


if __name__ == "__main__":
    px = prices(); full = "--all" in sys.argv
    todo = list(EVENTS) if full else started(px)
    print(f"History check, S&P 500 close {px.index[-1].date()}: " + (f"{len(EVENTS)} events on the list" if full else f"{len(todo)} of {len(EVENTS)} listed events started today"))
    if todo:
        t = table(px)
        for key in todo:
            print("  " + line(key, t[key]))
