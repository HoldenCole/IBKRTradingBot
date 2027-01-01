"""Real companies under 50 cents: reported sales, cash and debt from SEC filings next to the price, and how such stocks have done since 2019.

    python3 -W ignore -m research.penny.real <price folder> <folder of SEC frames>       descriptive; a list for judgement, not a signal
"""
import glob, json, re, sys

import numpy as np, pandas as pd

from research.penny.setups import common
from research.penny.watchlist import adjust

REV = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax"]
DROP = r"\b(inc|incorporated|corp|corporation|co|company|ltd|limited|plc|holdings?|group|the|sa|nv|lp|llc|trust|class|common|ordinary|shares?|stock|american|depositary|new|de|international)\b"


def key(n):
    n = re.split(r" - | class | common | ordinary | american depositary|\bsubordinate", str(n).lower())[0]; n = re.sub(r"/.*?/|/\w+$|\(.*?\)", " ", n); return re.sub(r"[^a-z0-9]", "", re.sub(DROP, " ", re.sub(r"[.,']", "", n)))


def frame(d, tag, per):
    try: return {r["cik"]: (r["entityName"], r["val"]) for r in json.load(open(f"{d}/{tag}_{per}.json"))["data"]}
    except FileNotFoundError: return {}


def sales(d, per):
    out = {}
    for t in REV:
        for c, (n, v) in frame(d, t, per).items(): out[c] = (n, max(v, out.get(c, ("", 0))[1]))
    return out


def by_name(m):
    k = {}
    for c, (n, v) in m.items(): k.setdefault(key(n), []).append((c, v))
    return {a: b[0] for a, b in k.items() if a and len(b) == 1}


def outcome(files, spl, name, rev, H=60):
    """First session of each month: price 10 to 60 cents, $250,000 a day. Next open to 60 sessions on; a stock that stops trading is taken at its last close."""
    px = pd.concat([pd.read_pickle(f) for f in files]); px = px[(px.close > 0) & (px.open > 0) & (px.volume > 0)]; sub = px[px.close < .6].act_symbol.unique(); end = pd.to_datetime(px.date).max(); out = []
    for s, g in px[px.act_symbol.isin(sub)].groupby("act_symbol"):
        k = key(name.get(s, "")); real = g.sort_values("date").close.values; g = adjust(g, spl.get(s, [])); d = pd.to_datetime(g.date); med = g.dollar.rolling(20).median().values; O, C = g.open.values, g.close.values; m = (d.dt.year * 12 + d.dt.month).values
        for i in range(40, len(g) - 1):
            if m[i] == m[i - 1] or not .1 <= real[i] <= .6 or med[i] < 250_000: continue
            j = min(i + H, len(g) - 1)
            if i + H > len(g) - 1 and (end - d.iloc[-1]).days < 7: continue
            y = d.iloc[i].year - (1 if d.iloc[i].month >= 4 else 2); v = rev.get(y, {}).get(k); path = C[i + 1:j + 1] / O[i + 1]
            if path.max() < 30: out.append((d.iloc[i], s, v[1] if v else np.nan, path.max(), path[-1]))
    return pd.DataFrame(out, columns=["date", "sym", "rev", "best", "end"])


if __name__ == "__main__":
    o, d = sys.argv[1:3]; rd = lambda f: pd.read_csv(f"{o}/{f}", keep_default_na=False, na_values=[""]); s = rd("symbol.csv"); name = dict(zip(s.act_symbol, s.security_name)); spl = {k: list(zip(g.ex_date, g.to_factor, g.for_factor)) for k, g in rd("split.csv").groupby("act_symbol")}
    x = rd("recent.csv"); x = x[(x.close > 0) & x.act_symbol.isin(common(s))]; last = x[x.date == x.date.max()]; x = x[x.act_symbol.isin(last.act_symbol[last.close < .75])]; A = by_name(sales(d, "CY2025")); Q = [by_name(sales(d, p)) for p in ("CY2026Q3", "CY2026Q2", "CY2026Q1", "CY2025Q3")]; inst = lambda t: {**by_name(frame(d, t, "CY2026Q2I")), **by_name(frame(d, t, "CY2026Q3I"))}
    B = {n: inst(t) for n, t in dict(cash="CashAndCashEquivalentsAtCarryingValue", equity="StockholdersEquity", debt="LongTermDebtNoncurrent", ca="AssetsCurrent", cl="LiabilitiesCurrent").items()}; ocf = by_name(frame(d, "NetCashProvidedByUsedInOperatingActivities", "CY2025")); rows = []
    for t, g in x.groupby("act_symbol"):
        g = adjust(g, spl.get(t, [])); k = key(name[t]); dol = g.dollar.tail(20).median(); mm = lambda z: z[k][1] / 1e6 if k in z else np.nan
        rows.append(dict(sym=t, name=name[t][:34], close=g.close.iloc[-1], dollar=dol / 1e6, high6=g.high.max(), low60=g.low.tail(60).min(), d20=g.close.iloc[-1] / g.close.iloc[-21] - 1 if len(g) > 21 else np.nan, rev25=mm(A), q3=mm(Q[0]), q2=mm(Q[1]), q3ly=mm(Q[3]), ocf=mm(ocf), **{n: mm(z) for n, z in B.items()}))
    T = pd.DataFrame(rows); T = T[T.dollar >= .1]; M = T[T.rev25.isna() & T.q2.isna()]; T.to_csv(o + "/real.csv", index=False); pd.set_option("display.width", 250); print(T[(T.rev25 >= 40) | (T.q2 >= 10)].sort_values("rev25", ascending=False).round(3).to_string(index=False)); print("\nNO US SALES FIGURE FOUND:", "; ".join(f"{r.sym} {r['name'][:24]} {r.close:.2f}" for _, r in M.sort_values("dollar", ascending=False).iterrows()))
    rev = {y: by_name(sales(d, f"CY{y}")) for y in range(2017, 2026)}; H = outcome([f for f in sorted(glob.glob(o + "/p20*.pkl")) if "p2019" in f or "p2023" in f], spl, name, rev); H.to_pickle(o + "/real_hist.pkl")
    for a, b in (("2019", "2022"), ("2023", "2026")):
        for nm, f in {"sales $100M+": H.rev >= 1e8, "sales $20M to $100M": (H.rev >= 2e7) & (H.rev < 1e8), "sales under $20M or none found": ~(H.rev >= 2e7)}.items(): q = H[f & (H.date >= a) & (H.date <= b + "-12-31")]; print(f"{a}-{b} {nm:32s} {len(q):5d} cases {q.sym.nunique():4d} stocks | doubled at some close {(q.best >= 2).mean():4.0%} | up 50% {(q.best >= 1.5).mean():4.0%} | ended down half or more {(q.end <= .5).mean():4.0%} | average {q.end.mean() - 1:+.0%} | typical {q.end.median() - 1:+.0%}")
