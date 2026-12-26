"""Entry 124 — do not buy SOXL within five days of a fast chip rebound. See PREREGISTRATION_124.md.

    python3 -m research.swing.study_rebound_filter
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.swing.data import CACHE, fetch_ohlc, load  # noqa: E402
from research.swing.lib import daily_features, perf  # noqa: E402
from research.swing.study_dissect import SIDE, account, engine  # noqa: E402

END = "2026-11-30"
ERAS_A = {"2000-06": ("2000-07-01", "2006-12-31"), "2007-26": ("2007-01-01", END)}
ERAS_B = {"1995-06": ("1995-06-01", "2006-12-31"), "2007-26": ("2007-01-01", END)}


def sox() -> pd.Series:
    f = CACHE / "ohlc_^SOX.csv"
    if not f.exists():
        fetch_ohlc("^SOX", "1994-01-01").to_csv(f)
    return pd.read_csv(f, index_col=0, parse_dates=True)["close"].loc[:END]


def rebound(c: pd.Series, gain=0.12, below=0.20) -> pd.Series:
    return (c / c.shift(4) - 1 >= gain) & (c / c.rolling(252, min_periods=250).max() - 1 <= -below)


def filter_on(c: pd.Series, gain=0.12, below=0.20, wait=5) -> pd.Series:
    """True at a close when the rebound condition held at any of the last `wait` closes, this one included."""
    return rebound(c, gain, below).astype(float).rolling(wait, min_periods=1).max() > 0


def era_stats(a, eras):
    return {k: perf(a.loc[x:y]) for k, (x, y) in eras.items()}


def better(new, base):
    return all(new[k]["CAGR"] > base[k]["CAGR"] and new[k]["maxDD"] >= base[k]["maxDD"] for k in base)


def show(lab, st):
    print(f"   {lab:34s} " + "  ".join(f"{k}: CAGR {p['CAGR']:+6.1%} maxDD {p['maxDD']:+5.0%}" for k, p in st.items()))


def part_a(c):
    data = {k: v[v.index <= END] for k, v in load().items()}
    feats = daily_features(data)
    rf = (data["^IRX"]["close"] / 100 / 252).reindex(feats.index).ffill().fillna(0.0)
    on = filter_on(c)
    kw = dict(ret_from={"SPY": "SMH", "QQQ": "SMH"}, start="2000-07-01")
    base, filt = engine(data, feats, **kw), engine(data, feats, veto=on, **kw)
    sb, sf = era_stats(account(base, rf), ERAS_A), era_stats(account(filt, rf), ERAS_A)
    print("=== Part A. SOXL swing strategy, with and without the filter ===")
    show("without", sb); show("with the filter", sf)
    t = base["trades"]
    blocked = t[on.reindex(t.entry).fillna(False).values]
    print(f"   trades without {len(t)}, with {len(filt['trades'])}; opened while the filter was ON: {len(blocked)}")
    for k, (x, y) in ERAS_A.items():
        b = blocked[(blocked.entry >= x) & (blocked.entry <= y)]; o = t[(t.entry >= x) & (t.entry <= y)].drop(b.index)
        print(f"      {k}: blocked {len(b)}" + (f", mean 1x return {b.ret1x.mean():+.2%}, win {(b.ret1x > 0).mean():.0%}" if len(b) else "")
              + f"; the rest {len(o)}, mean {o.ret1x.mean():+.2%}, win {(o.ret1x > 0).mean():.0%}")
    if len(blocked):
        print(blocked[["entry", "exit", "sym", "ret1x"]].to_string(index=False))
    print("   VERDICT A:", "too rare to judge" if len(blocked) < 10 else "PASSES" if better(sf, sb) else "fails")
    return rf


def spells(out):
    """Lengths of the consecutive out-of-market runs."""
    d = np.diff(np.r_[0, out.astype(int), 0]); return np.flatnonzero(d == -1) - np.flatnonzero(d == 1)


def random_out(lengths, n, rng):
    """The same spells in random order, with the in-market days split at random between them."""
    out, ln = np.zeros(n, bool), rng.permutation(lengths)
    starts = np.sort(rng.integers(0, n - ln.sum() + 1, len(ln))) + np.r_[0, np.cumsum(ln)[:-1]]
    for s, k in zip(starts, ln):
        out[s:s + k] = True
    return out


def held(lev, out):
    """Daily returns with cash on `out` days; a side is paid on each change."""
    return np.where(out, 0.0, lev) - np.abs(np.diff(np.r_[0, out.astype(int)])) * SIDE


def cagr(a):
    return np.prod(1 + a) ** (252 / len(a)) - 1


def part_b(c, irx):
    rf = (irx / 100 / 252).reindex(c.index).ffill()
    lev = (3 * c.pct_change() - 2 * (rf + 0.01 / 252) - 0.0095 / 252).loc["1995-06-01":]
    outs = lambda **k: filter_on(c, **k).shift(1, fill_value=False).reindex(lev.index)  # noqa: E731 - next session onwards
    out = outs()
    a = pd.Series(held(lev.values, out.values), index=lev.index)
    sb, sf = era_stats(lev, ERAS_B), era_stats(a, ERAS_B)
    print("\n=== Part B. 3x chip index held every day, with and without the filter ===")
    show("held every day", sb); show("cash for 5 sessions after", sf)
    c1 = better(sf, sb); print("   1. better in both eras:", c1)
    rng, c2 = np.random.default_rng(124), True
    for k, (x, y) in ERAS_B.items():
        l, o = lev.loc[x:y].values, out.loc[x:y].values
        real, ln = cagr(held(l, o)), spells(o)
        rnd = np.array([cagr(held(l, random_out(ln, len(l), rng))) for _ in range(1000)])
        p95 = np.percentile(rnd, 95); c2 &= real > p95
        print(f"   2. {k}: out {o.sum()} days in {len(ln)} spells ({o.mean():.1%}); filter {real:+.1%}, random median {np.median(rnd):+.1%}, "
              f"95th {p95:+.1%}, random runs that beat it {(rnd > real).mean():.1%}; mean 3x return on blocked days {l[o].mean():+.2%} vs {l[~o].mean():+.2%}")
    print("      beats the 95th percentile in both eras:", bool(c2))
    n = 0; print("   3. neighbours: CAGR change in points (first era / second era)")
    for g in (.10, .12, .15):
        for b in (.15, .20, .25):
            cells = []
            for w in (3, 5, 10):
                o = outs(gain=g, below=b, wait=w)
                d = [cagr(held(lev.loc[x:y].values, o.loc[x:y].values)) - cagr(lev.loc[x:y].values) for x, y in ERAS_B.values()]
                n += all(v > 0 for v in d); cells.append(f"wait {w:2d}: {d[0] * 100:+5.1f} / {d[1] * 100:+5.1f}")
            print(f"      gain {g:.0%}, below {b:.0%}  " + "   ".join(cells))
    print(f"      raise CAGR in both eras: {n} of 27")
    ev = [d for i, d in enumerate(out.index) if out.iloc[i] and (i == 0 or not out.iloc[i - 1])]
    r = pd.Series({d: np.prod(1 + lev.loc[d:].values[:spell]) - 1 for d, spell in zip(ev, spells(out.values))})
    print("   3x return missed, by spell, largest five:", {d.date().isoformat(): f"{v:+.0%}" for d, v in r.nlargest(5).items()})
    print("   3x loss avoided, by spell, largest five:", {d.date().isoformat(): f"{v:+.0%}" for d, v in r.nsmallest(5).items()})
    print("   VERDICT B:", "HOLDS" if c1 and c2 and n >= 18 else "does not hold")


def spell_detail(c, irx):
    """Added after the results (descriptive): each modern spell, and the second-era gain with one spell left out."""
    rf = (irx / 100 / 252).reindex(c.index).ffill()
    lev = (3 * c.pct_change() - 2 * (rf + 0.01 / 252) - 0.0095 / 252).loc["1995-06-01":]
    out = filter_on(c).shift(1, fill_value=False).reindex(lev.index)
    print("\n=== Added after the results: spell by spell ===")
    for k, (x, y) in ERAS_B.items():
        l, o = lev.loc[x:y], out.loc[x:y].values
        ln = spells(o); st = np.flatnonzero(np.diff(np.r_[0, o.astype(int)]) == 1); base = cagr(l.values)
        r = [np.prod(1 + l.values[s:s + n]) - 1 for s, n in zip(st, ln)]
        loo = []
        for s, n in zip(st, ln):
            q = o.copy(); q[s:s + n] = False; loo.append(cagr(held(l.values, q)) - base)
        print(f"   {k}: 3x fell in {sum(v < 0 for v in r)} of {len(r)} spells; gain {100 * (cagr(held(l.values, o)) - base):+.1f} points, "
              f"smallest gain with one spell left out {100 * min(loo):+.1f}")
        if k == "2007-26":
            for s, n, v, d in zip(st, ln, r, loo):
                print(f"      {l.index[s].date()} {n:2d} sessions, 3x {v:+.0%}; gain without this spell {100 * d:+.1f}")


def main():
    c = sox()
    print(f"^SOX {c.index[0].date()} to {c.index[-1].date()}")
    part_a(c)
    part_b(c, load()["^IRX"]["close"])
    spell_detail(c, load()["^IRX"]["close"])


if __name__ == "__main__":
    main()
