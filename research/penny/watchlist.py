"""Watchlists of stocks under 50 cents: quick movers and range traders. For the investor's own judgement; not a signal.

    python3 -W ignore -m research.penny.watchlist <folder> [history]     (recent.csv, symbol.csv, split.csv, optional otc.csv; history also needs p*.pkl)

Range, last 40 sessions: floor = 10th percentile of the lows, ceiling = 90th percentile of the highs. A range trader has a ceiling at least 20% over
the floor, has gone from one end to the other at least 3 times (closes in the bottom and top quarter), no drift (average close of the two halves within
a third of the band) and is still inside the band.
"""
import sys

import numpy as np, pandas as pd

W, MAXP = 40, .5


def adjust(g, sp):
    g = g.sort_values("date").copy(); d = pd.to_datetime(g.date).values; f = np.ones(len(g))
    for e, to, fo in sp: f[d < np.datetime64(e)] *= fo / to if to and fo else 1
    for k in ("open", "high", "low", "close"): g[k] = g[k].astype(float) * f
    g["dollar"] = g.close * g.volume / f; return g


def band(hi, lo, c):
    """Floor, ceiling, trips and range flag for windows of W days (rows)."""
    fl, ce = np.percentile(lo, 10, axis=1), np.percentile(hi, 90, axis=1); w = (ce - fl)[:, None]; pos = (c - fl[:, None]) / np.where(w > 0, w, np.nan); st = np.where(pos <= .25, -1, np.where(pos >= .75, 1, 0)); trips = np.zeros(len(c), int); last = np.zeros(len(c), int)
    for j in range(c.shape[1]): s = st[:, j]; trips += (s != 0) & (last != 0) & (s != last); last = np.where(s != 0, s, last)
    h = c.shape[1] // 2; drift = np.abs(c[:, h:].mean(1) - c[:, :h].mean(1)) / w[:, 0]; ok = (ce / fl >= 1.2) & (trips >= 3) & (drift <= 1 / 3) & (pos[:, -1] >= -.1) & (pos[:, -1] <= 1.1); return fl, ce, trips, pos[:, -1], ok


def row(g):
    g = g[g.volume > 0]
    if len(g) < W + 1: return None
    t = g.tail(W); fl, ce, tr, pos, ok = (x[0] for x in band(t.high.values[None], t.low.values[None], t.close.values[None])); m = g.tail(20); r = g.close.pct_change().tail(20); real = (m.high / m.low - 1)
    return dict(close=g.close.iloc[-1], dollar=m.dollar.median(), day_range=real.median(), big=int((r.abs() >= .1).sum()), d1=r.iloc[-1], d5=g.close.iloc[-1] / g.close.iloc[-6] - 1, relvol=g.volume.iloc[-1] / m.volume.median(), floor=fl, ceil=ce, width=ce / fl - 1, trips=tr, pos=pos, range=ok)


def history(files, spl):
    """From 2019: a stock under 50 cents closes in the bottom quarter of its window. Bought next open; does it reach the top quarter before a close 10% under the floor, within 10 sessions?"""
    sw = np.lib.stride_tricks.sliding_window_view; out = []; px = pd.concat([pd.read_pickle(f) for f in files]); px = px[(px.close > 0) & (px.open > 0) & (px.volume > 0)]; sub = px[px.close < MAXP].act_symbol.unique()
    for s, g in px[px.act_symbol.isin(sub)].groupby("act_symbol"):
        real = g.sort_values("date").close.values; g = adjust(g, spl.get(s, [])); n = len(g)
        if n < W + 12: continue
        fl, ce, tr, pos, ok = band(sw(g.high.values, W), sw(g.low.values, W), sw(g.close.values, W)); med = g.dollar.rolling(20).median().values; O, H, L, C = (g[k].values for k in ("open", "high", "low", "close")); d = pd.to_datetime(g.date).values
        for i in range(W - 1, n - 11):
            k = i - W + 1
            if real[i] >= MAXP or med[i] < 250_000 or pos[k] > .25 or pos[k] < -.1 or ce[k] / fl[k] < 1.2 or (d[i + 10] - d[i]) > np.timedelta64(25, "D"): continue
            tgt = fl[k] + .75 * (ce[k] - fl[k]); res, hit = C[i + 10] / O[i + 1] - 1, "neither"
            for j in range(i + 1, i + 11):
                if H[j] >= tgt and O[i + 1] < tgt: res, hit = max(tgt, O[j]) / O[i + 1] - 1, "ceiling"; break
                if C[j] < .9 * fl[k]: res, hit = C[j] / O[i + 1] - 1, "broke"; break
            if abs(np.log(C[i + 10] / O[i + 1])) < np.log(20): out.append((d[i], s, ok[k], hit, res))
    return pd.DataFrame(out, columns=["date", "sym", "range", "hit", "ret"])


if __name__ == "__main__":
    import glob, os; from research.penny.setups import common
    o = sys.argv[1]; rd = lambda f: pd.read_csv(f"{o}/{f}", keep_default_na=False, na_values=[""]); s = rd("symbol.csv"); spl = {k: list(zip(g.ex_date, g.to_factor, g.for_factor)) for k, g in rd("split.csv").groupby("act_symbol")}
    x = rd("recent.csv"); x = x[(x.close > 0) & x.act_symbol.isin(common(s))]; last = x[x.date == x.date.max()]; x = x[x.act_symbol.isin(last.act_symbol[last.close < MAXP])]
    R = {k: row(adjust(g, spl.get(k, []))) for k, g in x.groupby("act_symbol")}; T = pd.DataFrame({k: v for k, v in R.items() if v}).T.infer_objects(); T["where"] = "listed"
    if os.path.exists(f"{o}/otc.csv"): z = rd("otc.csv"); Z = pd.DataFrame({k: v for k, v in ((k, row(adjust(g, []))) for k, g in z.groupby("act_symbol")) if v}).T.infer_objects(); Z["where"] = "OTC"; T = pd.concat([T, Z])
    T = T[(T.close < MAXP) & (T.dollar >= 250_000)]; T = T.join(s.set_index("act_symbol")[["security_name", "financial_status"]]); T.to_csv(f"{o}/watch.csv"); print(x.date.max(), len(T), "names")
    cols = ["where", "close", "dollar", "day_range", "big", "d1", "d5", "relvol", "floor", "ceil", "trips", "pos", "financial_status"]; print("RANGE\n", T[T.range.astype(bool)].sort_values(["trips", "width"], ascending=False)[cols].round(3).to_string()); print("QUICK\n", T.sort_values("day_range", ascending=False)[cols].head(30).round(3).to_string())
    if len(sys.argv) > 2:
        H = history([f for f in sorted(glob.glob(o + "/p20*.pkl")) if "p2019" in f or "p2023" in f], spl); H["net"] = H.ret - .02
        for nm, e in {"range traders at the floor": H[H.range], "other stocks at the bottom of their band": H[~H.range]}.items():
            for a, b in (("2019", "2022"), ("2023", "2026")): q = e[(e.date >= a) & (e.date <= b + "-12-31")]; print(f"{nm:42s} {a}-{b}: {len(q):5d} days, {q.sym.nunique():4d} stocks, reached top quarter {(q.hit == 'ceiling').mean():.0%}, broke down {(q.hit == 'broke').mean():.0%}, average {q.groupby('date').net.mean().mean():+.1%}, typical {q.net.median():+.1%} after 2% costs")
