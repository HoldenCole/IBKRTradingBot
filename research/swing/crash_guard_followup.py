"""Entry 128, added after the results: checks on the insurance leads and on the plan before 1987."""
from research.swing.study_crash_guard import *  # noqa: F401,F403

raw = load(); spx = fetch_ohlc("^GSPC", "1927-12-01"); spx = spx[spx.index <= END]; c = spx["close"]
etf = {"SPY": raw["SPY"], "QQQ": raw["QQQ"]}; ix = {"SPY": raw["^GSPC"], "QQQ": raw["^NDX"]}
T = triggers(c); anyT = T.any(axis=1)
print("1. October 1987, triggers on at each close:"); print(T.loc["1987-10-06":"1987-10-19"].astype(int).to_string())
r = c.pct_change(); bad = (r.shift(-1) <= -0.06) & (c.index >= "1950")
print(f"   any trigger on before {(bad & anyT).sum()} of {bad.sum()} one-day falls of 6%+ since 1950; missed: {[str(c.index[c.index.get_loc(d) + 1].date()) for d in c.index[bad & ~anyT]]}")

m = world(raw, etf, etf, "2000-07-01", END); a, tr0 = run(m); d = m["days"]
sx = world(raw, etf, {k: raw["SMH"] for k in etf}, "2000-07-01", END); s, _ = run(sx)
i0, i1 = d.searchsorted(pd.Timestamp("2008-01-02")), d.searchsorted(pd.Timestamp("2025-12-12"))
tr = [x for x in tr0 if x[0] >= i0 and x[1] <= i1]; px = raw["SPY"]["raw_close"]; on = anyT.reindex(d).fillna(False).values; P = Puts(d)
print("\n2. Halves and SOXL (triggered puts, full cover): CAGR / maxDD / worst 5 sessions")
f = lambda x: f"{perf(x)['CAGR']:+6.1%} {perf(x)['maxDD']:+4.0%} {worst5(x):+4.0%}"
for otm in (None, .05, .10, .15):
    add = 0 if otm is None else insure(m, tr, P, px, otm, on)[0]
    x, y = (a + add).iloc[i0:i1 + 1], (s + add).iloc[i0:i1 + 1]
    print(f"   {'no puts' if otm is None else f'{otm:.0%} below':10s} 3x plan 2008-16 {f(x.loc[:'2016'])} | 2017-25 {f(x.loc['2017':])}   SOXL 2008-25 {f(y)}")

print("\n3. Real size: $1,000 plus $150 a month, 2008-2025, whole SPY contracts (at least one) while a trade is open and a trigger is on")
camp = []
open_ = np.zeros(len(d))
for i, j, sy, z in tr:
    open_[i:j] += z
k = i0
while k < i1:
    if open_[k] > 0 and on[k]:
        e = k
        while open_[e] > 0:
            e += 1
        camp.append((k, e)); k = e
    k += 1
yrs = (d[i1] - d[i0]).days / 365.25; print(f"   {len(camp)} triggered spells, {len(camp) / yrs:.1f} a year")
for lab, ser in (("3x plan", a), ("SOXL", s)):
    for otm in (None, .10, .15, .20):
        bal = paid = 1000.0; idx = 1000.0; pk = 1.0; ix_ = 1.0; dd = 0; prem = back = 0.0; mon = d[i0].to_period("M"); pos = None; starts = dict(camp); big = 0
        for t in range(i0, i1 + 1):
            if d[t].to_period("M") != mon:
                bal += 150; paid += 150; mon = d[t].to_period("M")
            b0 = bal; bal *= 1 + ser.iloc[t]
            if pos:
                bid, mid = P.value(d[t], pos[0], pos[1], px[d[t]]); v = (bid if t == pos[4] else mid) * 100 * pos[2]; bal += v - pos[3]; pos[3] = v
                if t == pos[4]:
                    bal -= .65 * pos[2]; back += v; pos = None
            if otm and t in starts and not pos:
                q = P.buy(d[t], px[d[t]], otm)
                if q:
                    n = max(1, round(3 * open_[t] * bal / (100 * px[d[t]]))); cost = q[2] * 100 * n; big = max(big, cost / bal)
                    if cost < .25 * bal:
                        bal -= .65 * n; prem += cost; pos = [q[0], q[1], n, cost, starts[t]]
            ix_ *= bal / b0; pk = max(pk, ix_); dd = min(dd, ix_ / pk - 1)
        print(f"   {lab:8s} {'no puts' if otm is None else f'puts {otm:.0%} below':16s} ${bal:>9,.0f} from ${paid:,.0f}, worst fall {dd:+.0%}" + (f"; spent ${prem:,.0f}, got back ${back:,.0f}; dearest put {big:.0%} of the account" if otm else ""))

print("\n4. The dip signal on the plain S&P 500 (no leverage, no costs, no gate), by decade")
e, r2 = entry_rule(spx); x = exit_rule(spx); rows = []; i = 0; v = c.values; ev, xv = e.values, x.values
while i < len(c) - 11:
    if ev[i]:
        j = next((k for k in range(i + 1, i + 11) if xv[k]), i + 10); rows.append((c.index[i], v[j] / v[i] - 1, j - i)); i = j
    else:
        i += 1
t = pd.DataFrame(rows, columns=["d", "ret", "n"]); t["dec"] = t.d.dt.year // 10 * 10; ac = {k: g.autocorr(1) for k, g in r.groupby(r.index.year // 10 * 10)}
g = t.groupby("dec").agg(trades=("ret", "size"), mean=("ret", "mean"), won=("ret", lambda q: (q > 0).mean())); g["day-to-day correlation"] = pd.Series(ac); print(g.round(4).to_string())
