"""What if 2027 is like 2000? The 2000 to 2003 replay of entry 159 with matrix v21 and half Aggressive, half Moderate added. Descriptive (user request).

"heavy": the S&P 500 is rebuilt with tech at 43% of it, as now, instead of a third as in March 2000, so the rules read a more tech-driven index.

    python3 -m research.like_2000 <file to save>
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import crash_replay as cr, timing as t

THEN, NOW_ = .335, .43; real = cr.history
t.GUARDED = {**t.GUARDED, "AGG": .5}


def drift(w, tech, rest): a = w * np.r_[1, (1 + tech).cumprod()[:-1]]; b = (1 - w) * np.r_[1, (1 + rest).cumprod()[:-1]]; return a / (a + b)


def heavy(k, now):
    r, irx, g = real(k, now); tech = r["XLK"].fillna(0).values; rest = np.zeros(len(g)); a, b = THEN, 1 - THEN
    for j, x in enumerate(g.values): w = a / (a + b); rest[j] = (x - w * tech[j]) / (1 - w); a *= 1 + tech[j]; b *= 1 + rest[j]
    w = drift(NOW_, tech, rest); new = w * tech + (1 - w) * rest; r = r.copy(); r["SPY"] = r["SPY"] + new - g.values; return r, irx, pd.Series(new, index=g.index)


def job(a): cr.history = heavy if a[2] else real; return a, cr.play(("2000-02", a[0], a[1]))[1:]


if __name__ == "__main__":
    cr.ready(); J = [(l, u, h) for h in (0, 1) for u in (0, 1) for l in cr.LAGS]
    with get_context("fork").Pool(4) as p: X = dict(p.map(job, J, chunksize=1))
    for h in (0, 1):
        for u in (0, 1):
            print(f"\n{'S&P 500 with tech at 43%' if h else 'S&P 500 as it was'}, {'after a 12% rally, from 100% QLD' if u else 'January portfolio'}: average of four start dates")
            for c in ("VAGG", "AGG", "HALF", "MOD", "SPY", "QQQ", "QLD"):
                R = [X[l, u, h][0] for l in cr.LAGS]; R = [(.5 * (1 + x.AGG).cumprod() + .5 * (1 + x.MOD).cumprod()).pipe(lambda q: q.pct_change().fillna(q.iloc[0] - 1)) if c == "HALF" else x[c] for x in R]; z = [cr.low(x) for x in R]; q = [a[2] for a in z]; back = [next((i for i in range(a[1], len(a[2])) if a[2][i] >= 1), None) for a in z]
                print(f"  {c:5s} worst fall {np.mean([a[0] for a in z]):.0%} ({min(a[0] for a in z):.0%} to {max(a[0] for a in z):.0%}), lowest value {np.mean([a.min() for a in q]) * 20000:,.0f}, low after {np.mean([a[1] for a in z]) / 21:.0f} months | after 1m {np.mean([a[21] for a in q]) - 1:+.0%}  3m {np.mean([a[63] for a in q]) - 1:+.0%}  6m {np.mean([a[126] for a in q]) - 1:+.0%}  12m {np.mean([a[252] for a in q]) - 1:+.0%}  24m {np.mean([a[504] for a in q]) - 1:+.0%}  end 2003 {np.mean([a[-1] for a in q]) - 1:+.0%} | months to get back {[None if b is None else round(b / 21) for b in back]}")
    for h in (0, 1):
        o, W, m, d = X[0, 1, h]; q = (1 + o.AGG).cumprod(); me = pd.Series(range(len(d)), index=d).groupby(d.to_period("M")).last(); print("\nAggressive after a rally, month by month, first 24", "(tech at 43%)" if h else ""); print("; ".join(f"{p} {q.iloc[j]:.2f} QLD {W.QLD.iloc[j]:.0%} S&P {m.iloc[j]:+.0%}" for p, j in me.iloc[:24].items()))
    if len(sys.argv) > 1: pd.to_pickle({a: (v[0], v[3]) for a, v in X.items()}, sys.argv[1])
