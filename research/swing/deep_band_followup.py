"""Entry 127, added after the results: why bigger size did not help, and what October 1987 did to the baseline."""
from research.swing.study_deep_band import END, load, perf, run, world

raw = load(); etf = {"SPY": raw["SPY"], "QQQ": raw["QQQ"]}; ix = {"SPY": raw["^GSPC"], "QQQ": raw["^NDX"]}
w = world(raw, etf, {k: raw["SMH"] for k in etf}, "2000-07-01", END)
a, t = run(w); ab, tb = run(w, big=True)
d = t[t.deep]
pair = [((t.sym != x.sym) & (t.entry <= x.exit) & (t.exit > x.entry)).any() for x in d.itertuples()]
print(f"baseline SOXL: {len(d)} deep breaks already bought at half size, mean {d.ret.mean():+.1%}; the other slot was also used during {sum(pair)} of them")
key = set(zip(tb.entry, tb.sym)); lost = t[[(x.entry, x.sym) not in key for x in t.itertuples()]]
print(f"bigger size skipped {len(lost)} baseline trades (no cash left), mean {lost.ret.mean():+.1%}")
big = tb[tb.w > 0.5]; print(f"trades that actually got more than half: {len(big)}, mean {big.ret.mean():+.1%}")
for lab, hold in (("3x index", 3), ("unlevered index", 1)):
    a, t = run(world(raw, ix, ix, "1987-01-01", "1995-05-31", lev=hold)); o = t[(t.exit >= "1987-10-01") & (t.entry <= "1987-11-30")]
    print(f"\nlive rule on the {lab}, 1987: Oct 19 day {a.loc['1987-10-19']:+.1%}, Oct 14-20 {(1 + a.loc['1987-10-14':'1987-10-20']).prod() - 1:+.1%}, 1987-95 maxDD {perf(a)['maxDD']:+.0%}")
    print(o[["entry", "exit", "sym", "w", "deep", "gate", "ret"]].to_string(index=False))
