"""Entry 141 (descriptive): chips 30%+ below their one-year high while the S&P 500 is within 10% of its own. What came next?

    python3 -m research.chips_lead
"""
import pandas as pd
from research.swing.data import fetch_ohlc

g = lambda t, s="1984-01-01": fetch_ohlc(t, s)["close"].dropna()
sp, sox, fs, rut, rsp = (g(t) for t in ("^GSPC", "^SOX", "FSELX", "^RUT", "RSP"))
dd = lambda s: s / s.rolling(252, min_periods=120).max() - 1
fwd = lambda d, n: sp.iloc[min(sp.index.get_loc(d) + n, len(sp) - 1)] / sp[d] - 1


def table(name, chip, cut):
    x = pd.DataFrame({"c": dd(chip), "s": dd(sp), "r": dd(rut), "p": sp / sp.rolling(200).mean() - 1}).dropna(subset=["c", "s"]); on = (x.c <= -cut) & (x.s >= -.10)
    print(f"\n{name} {cut:.0%}+ below, S&P within 10%: {int(on.sum())} days"); last = None; rows = []
    for d in x.index[on]:
        if last is None or (d - last).days > 182:
            i = sp.index.get_loc(d); full = i + 252 < len(sp); w = sp.iloc[i:i + 253]; rows.append(dict(date=d.date(), chips=f"{x.c[d]:.0%}", sp=f"{x.s[d]:.0%}", small=f"{x.r[d]:.0%}" if x.r[d] == x.r[d] else "", vs200=f"{x.p[d]:+.0%}", m3=f"{fwd(d, 63):+.0%}", m6=f"{fwd(d, 126):+.0%}", m12=f"{fwd(d, 252):+.0%}" if full else "-", worst12=f"{w.min() / sp[d] - 1:.0%}"))
        last = d
    print(pd.DataFrame(rows).to_string())


if __name__ == "__main__":
    table("SOX index", sox, .30); table("FSELX fund", fs, .30)
    print("\nall days, S&P: 12m mean", f"{(sp.shift(-252) / sp - 1).dropna().mean():+.1%}", "down share", f"{((sp.shift(-252) / sp - 1).dropna() < 0).mean():.0%}")
    print("\nin the big falls, S&P high to low: S&P / chips / small caps / equal weight")
    for a, b in (("2000-03-24", "2002-10-09"), ("2007-10-09", "2009-03-09"), ("2018-09-20", "2018-12-24"), ("2020-02-19", "2020-03-23"), ("2022-01-03", "2022-10-12"), ("2025-02-19", "2025-04-08"), ("2026-10-06", "2026-12-15")):
        print(a, b, " ".join(f"{n} {s.asof(b) / s.asof(a) - 1:+.0%}" if s.index[0] <= pd.Timestamp(a) else f"{n} n/a" for n, s in (("S&P", sp), ("SOX", sox), ("RUT", rut), ("RSP", rsp))))
    d = sp.index[-1]; r = lambda s: s.pct_change().loc["2026-06-01":]
    print("\nnow:", d.date(), "SOX", f"{dd(sox).iloc[-1]:.0%}", "S&P", f"{dd(sp).iloc[-1]:.0%}", "RUT", f"{dd(rut).iloc[-1]:.0%}", "RSP", f"{dd(rsp).iloc[-1]:.0%}")
    k = pd.DataFrame({"sox": r(sox), "sp": r(sp), "rsp": r(rsp)}).dropna(); bad = k[k.sox <= -.04]
    print(f"days since June with SOX down 4%+: {len(bad)}, mean S&P {bad.sp.mean():+.1%}, mean equal weight {bad.rsp.mean():+.1%}, equal weight up on {int((bad.rsp > 0).sum())}"); print("correlation RSP with SOX by quarter:", {str(q): round(v.sox.corr(v.rsp), 2) for q, v in k.groupby(k.index.to_period('Q'))})
