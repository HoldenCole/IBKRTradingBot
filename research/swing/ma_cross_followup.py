"""Entry 129, added after the results: real funds in both legs, October 1987, and half trend / half swing (post-hoc)."""
from research.swing.study_ma_cross import *  # noqa: F401,F403

raw = load(); bill = fetch_ohlc("^IRX", "1950-01-01"); spx = fetch_ohlc("^GSPC", "1927-12-01"); spx = spx[spx.index <= END]
sox = pd.read_csv(CACHE / "ohlc_^SOX.csv", index_col=0, parse_dates=True); sig = {"SPX": spx["close"], "NDX": raw["^NDX"]["close"], "SOX": sox["close"]}
etf = {"SPY": raw["SPY"], "QQQ": raw["QQQ"]}; ix = {"SPY": raw["^GSPC"], "QQQ": raw["^NDX"]}
F = {f: pd.read_csv(CACHE / f"lev3_{f}.csv", index_col=0, parse_dates=True) for f in ("UPRO", "TQQQ", "SOXL")}
fm = lambda a: f"{perf(a)['CAGR']:+6.1%} {perf(a)['maxDD']:+5.0%}"

print("1. Real funds in both legs, June 2011 to November 2026, $1,000 plus $150 a month")
wl = {"SOX": world(raw, etf, {k: F["SOXL"] for k in etf}, "2011-06-01", END, lev=1), "x": world(raw, etf, {"SPY": F["UPRO"], "QQQ": F["TQQQ"]}, "2011-06-01", END, lev=1)}
real = {}
for m, f in (("SPX", "UPRO"), ("NDX", "TQQQ"), ("SOX", "SOXL")):
    w = wl.get(m, wl["x"]); d = w["days"]; P = swing_bills(w); g = F[f]["close"].pct_change().reindex(d).fillna(0.0); rf = pd.Series(w["rf"], index=d)
    print(f"   {f}: buy and hold {fm(g)} ${money(g)[0]:,.0f}; swing plan {fm(P)} ${money(P)[0]:,.0f}")
    for p in PAIRS:
        u = up_state(sig[m], p).reindex(d).ffill(); c, _ = combine(u, g, rf); s, _ = combine(u, g, P); h = (c + P) / 2; real[m, p] = h
        print(f"      {p[0]}/{p[1]:<4d} cash {fm(c)} ${money(c)[0]:>9,.0f} | swing in the downtrend {fm(s)} ${money(s)[0]:>9,.0f} | half trend, half swing plan {fm(h)} ${money(h)[0]:>9,.0f}")

print("\n2. Was each trigger already in cash on 19 October 1987?")
for m in ("SPX", "NDX"):
    print(f"   {NAME[m]}: " + ", ".join(f"{p[0]}/{p[1]} {'IN THE FUND' if up_state(sig[m], p).loc['1987-10-16'] else 'cash'}" for p in PAIRS))
print("   since 1950, on the eve of the S&P 500's 19 one-day falls of 6%+: " + ", ".join(
    f"{p[0]}/{p[1]} in cash for {int((~up_state(sig['SPX'], p)[(sig['SPX'].pct_change().shift(-1) <= -.06) & (sig['SPX'].index >= '1950')].astype(bool)).sum())}" for p in PAIRS))

print("\n3. Half 3x S&P 500 trend rule (cash in the downtrend), half swing plan, synthetic, reset daily")
W = {"main": world(raw, etf, etf, "2000-07-01", END), "1987-95": world(raw, ix, ix, "1987-01-01", "1995-05-31"), "1950-86": old_world(spx, bill, "1950-01-01", "1986-12-31"), "1928-49": old_world(spx, bill, "1928-10-15", "1949-12-31")}
wS = world(raw, etf, {k: raw["SMH"] for k in etf}, "2000-07-01", END); S = swing_bills(wS)
cols = [*MAIN, "2000-26", "1987-95", "1950-86", "1928-49"]; print(" " * 34 + "".join(f"{c:>14s}" for c in cols))
def row(lab, x):
    v = {**{k: x["main"].loc[a:b] for k, (a, b) in MAIN.items()}, "2000-26": x["main"], **{k: x[k] for k in x if k != "main"}}
    print(f"   {lab:31s}" + "".join(f"  {fm(v[c])}" if c in v else " " * 14 for c in cols))
P = {k: swing_bills(w, 1.0 if k in ("1950-86", "1928-49") else .5) for k, w in W.items()}; row("swing plan (3x)", P); row("swing plan (SOXL)", {"main": S})
for p in PAIRS:
    C = {}
    for k, w in W.items():
        d = w["days"]; rf = pd.Series(w["rf"], index=d); r = (raw["SPY"]["close"] if k == "main" else sig["SPX"]).pct_change().reindex(d).fillna(0.0)
        C[k] = combine(up_state(sig["SPX"], p).reindex(d).ffill(), lev_ret(r, rf), rf)[0]
    row(f"{p[0]}/{p[1]} trend alone", C); row(f"{p[0]}/{p[1]} + swing (3x)", {k: (C[k] + P[k]) / 2 for k in W}); row(f"{p[0]}/{p[1]} + swing (SOXL)", {"main": (C["main"] + S) / 2})
