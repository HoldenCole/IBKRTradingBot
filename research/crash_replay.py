"""Entry 159 — five past crashes replayed on the January 2027 portfolio (user direction). Descriptive.

Prices run to the last close, stay flat to 31 December, then follow the real daily moves that came after each S&P 500 peak.
Every rule reads the joined prices, so it starts from today's averages. Each crash also starts 5, 10 and 15 trading days
later, because the rules read the month end and the date matters (entry 158).

    python3 -m research.crash_replay [file to save the paths]
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import timing as t
from research.sell_triggers import COST, E, P
from research.swing.data import fetch_ohlc

CRASH = {"1987": ("1987-08-25", "1988-12-30"), "2000-02": ("2000-03-24", "2003-12-31"), "2008": ("2007-10-09", "2009-12-31"), "2020": ("2020-02-19", "2020-12-31"), "2022": ("2022-01-03", "2023-12-29")}
OLD = {"SPY": "VFINX", "QQQ": "NDX", "TLT": "VUSTX", "GLD": "CEF", "GDX": "FSAGX", "XLE": "FSENX", "XLP": "FDFAX", "DBC": "GSCI", "USO": "GSCI", "XLY": "FSRPX", "XRT": "FSRPX", "XLF": "FIDSX", "KRE": "FIDSX", "XLK": "FSPTX", "SMH": "FSELX", "XLI": "FSDPX", "XLB": "FSCHX", "XLV": "FSPHX", "XBI": "FBIOX", "XLU": "FSUTX", "IYR": "VFINX", "IYT": "FSRFX", "XHB": "FSHOX", "ITB": "FSHOX"}
VERSIONS = None      # entry 160 sets {name: f(S&P 500, Nasdaq-100)}; play() then returns AGG and VAGG returns for each
START = pd.Timestamp("2026-12-31"); LAGS = (0, 5, 10, 15); RALLY = 63      # days of a 12% rise first, in the harsher case that starts from 100% QLD
TIERS = ("AGG", "VAGG", "MOD")      # what play() returns with VERSIONS; a study may add CONS
CALM = ("TLT", "IEF", "SHY", "GLD", "GDX", "DBC", "USO")


def history(k, now):
    """Daily moves after the peak for every fund in the live engine, bill rate, and the S&P 500 index."""
    a, b = CRASH[k]; g = SPX.loc[a:b].pct_change().iloc[1:]
    if a > "2006": p = now.loc[a:b]; r = p.pct_change().iloc[1:]; irx = p["^IRX"].iloc[1:]
    else: p = P.load_all().loc[a:b]; q = p.pct_change().iloc[1:]; r = pd.DataFrame({x: q[y] for x, y in OLD.items()}); irx = p["IRX"].iloc[1:]; r["SHY"] = irx / 100 / 252; r["IEF"] = .5 * r.TLT + .5 * r.SHY
    keep = r["SPY"].notna(); return r[keep], irx.reindex(r.index[keep]).ffill(), g.reindex(r.index[keep]).fillna(0)


def play(a):
    k, shift, up = a; lag = shift + RALLY * up; r, irx, g = history(k, NOW); px = NOW.loc["2024-06":].copy(); flat = pd.bdate_range(px.index[-1] + pd.Timedelta(days=1), START); px = pd.concat([px, pd.DataFrame([px.iloc[-1]] * len(flat), index=flat)]); n = lag + len(r); new = pd.bdate_range(START + pd.Timedelta(days=1), periods=n)
    full = pd.concat([pd.DataFrame(0.0, index=range(lag), columns=r.columns).add(pd.Series({c: 0.0 if c in CALM or not up else 1.12 ** (1 / lag) - 1 for c in r.columns})), r]).set_axis(new); path = (1 + full.fillna(0)).cumprod(); add = pd.DataFrame({c: px[c].ffill().iloc[-1] * path[c] for c in px if c in path}); add["^IRX"] = np.r_[np.full(lag, irx.iloc[0]), irx.values]; px = pd.concat([px, add.reindex(columns=px.columns)]); px["SCO"] = np.nan
    s = SPX.loc["2024-06":]; s = pd.concat([s, pd.Series(s.iloc[-1], index=pd.bdate_range(s.index[-1] + pd.Timedelta(days=1), START))]); c = pd.concat([s, pd.Series(s.iloc[-1] * np.cumprod(1 + np.r_[np.full(lag, 1.12 ** (1 / lag) - 1 if up else 0.0), g.values]), index=new)])
    if VERSIONS:
        z = NDX.loc["2024-06":]; z = pd.concat([z, pd.Series(z.iloc[-1], index=pd.bdate_range(z.index[-1] + pd.Timedelta(days=1), START))]); gz = NDX.loc[CRASH[k][0]:CRASH[k][1]].pct_change().reindex(r.index).fillna(0); z = pd.concat([z, pd.Series(z.iloc[-1] * np.cumprod(1 + np.r_[np.full(lag, 1.12 ** (1 / lag) - 1 if up else 0.0), gz.values]), index=new)]); t.LEVEL = {v: f(c, z.reindex(c.index).ffill()) for v, f in VERSIONS.items()}
    load, E.load_all = E.load_all, lambda: px; rets = E.build(px, first_stamp="2025-08-01")[0]; t.ERA = {("AGG", t.N[1]): {"rets": rets, "c": c}}
    if VERSIONS:
        keep = {}; real = t.steps.forced; t.steps.forced = lambda mod, s: keep.setdefault(0, real(mod, s)); R = rets.fillna(0.0)
        tiers = t.T
        try:
            W = {v: t.weights((t.N[1], 0, "P1", v))[1] for v in VERSIONS}
            if "CONS" in TIERS: t.T = ("CONS",); [W[v].update(t.weights((t.N[1], 0, "now", v))[1]) for v in VERSIONS]      # Conservative keeps the single 10-month line
        finally: t.T = tiers; t.steps.forced = real; E.load_all = load
        return a, {(v, x): t.ret(W[v][x].loc[new[0] - pd.Timedelta(days=7):], R).loc[new[0]:].iloc[lag:] for v in W for x in TIERS}
    try: W = {v: t.weights((t.N[1], 0, "P1", v))[1] for v in (1, 0)}
    finally: E.load_all = load
    R = rets.fillna(0.0); out = {}
    for x in ("AGG", "VAGG", "MOD"): w = W[1][x].loc[new[0] - pd.Timedelta(days=7):]; out[x] = ((w * R.loc[w.index]).sum(axis=1) - COST * w.diff().abs().sum(axis=1)).loc[new[0]:]
    w0 = W[0]["AGG"].loc[new[lag]]; units = (1 + R.loc[new[lag:], w0.index[w0 > 0]]).cumprod() * w0[w0 > 0]; out["AGG never touched"] = units.sum(axis=1).pct_change().fillna(units.sum(axis=1).iloc[0] - 1)
    out["75/25 AGG/VAGG"] = .75 * out["AGG"] + .25 * out["VAGG"]
    for b in ("QQQ", "SPY", "QLD"): out[b] = R[b].loc[new]
    m = c / c.rolling(200).mean() - 1; return a, pd.DataFrame(out).iloc[lag:], W[1]["AGG"].loc[new[lag]:], m.loc[new[lag]:], r.index


def low(r): q = (1 + r).cumprod(); q0 = np.r_[1.0, q.values]; f = q0 / np.maximum.accumulate(q0) - 1; i = int(f.argmin()); return f.min(), i, q0


def ready():
    """Prices to the last close, with 22 December 2026 filled."""
    global SPX, NOW, NDX
    SPX = fetch_ohlc("^GSPC", "1985-01-01")["raw_close"].dropna(); NDX = fetch_ohlc("^NDX", "1985-10-01")["raw_close"].dropna(); NOW = E.load_all(); tail = {}
    from src.data.yahoo import fetch_yahoo_daily
    with __import__("concurrent.futures", fromlist=["x"]).ThreadPoolExecutor(6) as ex: tail = dict(zip(NOW.columns, ex.map(lambda c: fetch_yahoo_daily(c, "1mo"), NOW.columns)))
    last = NOW.index[-1]; ext = pd.DataFrame({c: s / (s.asof(last)) * NOW[c].ffill().iloc[-1] for c, s in tail.items()}); NOW = pd.concat([NOW, ext[ext.index > last]]); SPX.loc[pd.Timestamp("2026-12-22")] = fetch_yahoo_daily("^GSPC", "1mo").loc["2026-12-22"]; SPX = SPX.sort_index(); NDX.loc[pd.Timestamp("2026-12-22")] = fetch_yahoo_daily("^NDX", "1mo").loc["2026-12-22"]; NDX = NDX.sort_index(); print("prices to", NOW.index[-1].date(), "SPY", round(tail["SPY"].iloc[-1], 2), "S&P 500", round(SPX.iloc[-1], 2))


if __name__ == "__main__":
    ready()
    with get_context("fork").Pool(4) as p: X = {a: rest for a, *rest in p.map(play, [(k, l, u) for u in (0, 1) for k in CRASH for l in LAGS], chunksize=1)}
    for u in (0, 1): print(("harsher case, " if u else "January, ") + "holdings when the crash starts:", [{c: round(v * 100, 1) for c, v in X["2008", l, u][1].iloc[0].sort_values(ascending=False).items() if v > 1e-6} for l in LAGS[:1 + 3 * u]])
    for k, u in [(k, u) for u in (0, 1) for k in CRASH]:
        print(f"\n{k}{', after a rally' if u else ', January portfolio'}: worst fall (trading days to the low) / after 12 months / at the end; range over the four start dates")
        for c in X[k, 0, u][0].columns:
            z = [low(X[k, l, u][0][c]) for l in LAGS]; f, i, q = z[0]; y = min(252, len(q) - 1); one = [low(X[k, l, u][0][c].iloc[:21])[2][-1] - 1 for l in LAGS]; print(f"  {c:18s}{f:5.0%} ({i:3d})   12m {q[y] - 1:+5.0%}   end {q[-1] - 1:+5.0%}   first month {np.mean(one):+.0%}   falls {min(a[0] for a in z):.0%} to {max(a[0] for a in z):.0%}, average {np.mean([a[0] for a in z]):.0%}   end average {np.mean([a[2][-1] - 1 for a in z]):+.0%}")
    for k in CRASH:
        o, W, m, real = X[k, 0, 0]; q = (1 + o.AGG).cumprod(); ch = W.diff().abs().sum(axis=1) > .02; print(f"\n{k}: Aggressive, every trade (day, real date, value before, S&P against its 200-day, new holdings)")
        for d in W.index[ch][:14]: j = W.index.get_loc(d); print(f"  day {j:3d}  {real[min(j, len(real) - 1)].date()}  {q.iloc[j - 1]:.2f}  {m.iloc[j - 1]:+.1%}  " + ", ".join(f"{c} {v * 100:.0f}" for c, v in W.loc[d].sort_values(ascending=False).items() if v > .005))
        print(f"  trades in all: {int(ch.sum())} over {len(W)} days")
        for u in (0, 1): print("   " + ("after a rally" if u else "January") + ": days until QLD is under 10%, until 50% or more again, trades in 12 months, by start date:", [(int((x := X[k, l, u][1].QLD).lt(.1).values.argmax()), (lambda z: int(z.argmax()) if z.any() else None)((x.ge(.5) & x.lt(.1).cummax()).values), int((X[k, l, u][1].diff().abs().sum(axis=1).iloc[:252] > .02).sum())) for l in LAGS])
    if len(sys.argv) > 1: pd.to_pickle(X, sys.argv[1])
