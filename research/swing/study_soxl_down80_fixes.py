"""Entry 167: four changes to the 80%-down buy of a 3x chip fund (PREREGISTRATION_167.md).

    python3 -W ignore -m research.swing.study_soxl_down80_fixes <file saved by study_soxl_down80>
"""
import sys

import numpy as np, pandas as pd

COST = .0005; NAMES = {"base": "a third at the double", "V1": "half at the double", "V2": "wait for the 50-day", "V3": "wait for the 200-day", "V4": "buy in three steps"}


def trade(i, part, steps, cut):
    """Final value of $1, the lowest value on the way, months to the end and whether it is still open."""
    spent, units, cash, cost0, above, sold, low = 0.0, 0.0, 1.0, 0.0, False, False, 1.0; todo = list(steps); hi = H[i]
    for j in range(i, len(p)):
        while todo and (j == i and len(todo) == len(steps) or p[j] / hi - 1 <= -todo[0]):
            if sold: break
            a = 1 / len(steps); units += a * (1 - COST) / p[j]; cash -= a; spent += a; todo.pop(0)
        above |= p[j] > S[j]; avg = spent / units if units else p[j]
        if not sold and j > i and p[j] >= 2 * avg: k = units * part; cash += k * p[j] * (1 - COST); units -= k; sold = True
        if j > i and above and p[j] < S[j]: cash += units * p[j] * (1 - COST); return cash, min(low, cash), (j - i) / 21, False, j
        low = min(low, cash + units * p[j])
    return cash + units * p[-1], low, (len(p) - 1 - i) / 21, True, len(p) - 1


def cases(v, cut, steps=None):
    out, i, armed = [], 252, False; avg = {"V2": F, "V3": S}.get(v)
    while i < len(p):
        if dd[i] <= -cut and dd[i - 1] > -cut: armed = True
        if armed and (avg is None or p[i] > avg[i]):
            armed = False; t = trade(i, .5 if v == "V1" else 1 / 3, steps or (cut,), cut); out.append((d[i], *t[:4])); i = t[4]
            if t[3]: break
        i += 1
    return out


if __name__ == "__main__":
    q = pd.read_pickle(sys.argv[1])["q"]; d, p = q.index, q.values; S, F, H = q.rolling(200).mean().values, q.rolling(50).mean().values, q.rolling(252, min_periods=1).max().values; dd = p / H - 1; res = {}
    ST = {.8: (.8, .9, .95), .7: (.7, .85, .92), .9: (.85, .93, .97)}; cutv = lambda v, c: .85 if v == "V4" and c == .9 else c
    for v in NAMES:
        for c in (.8, .7, .9):
            x = cases(v, cutv(v, c), ST[c] if v == "V4" else None); y = [z for z in x if z[0].year < 2026]; f = np.array([z[1] for z in y]); era = np.array([z[0].year >= 2010 for z in y]); res[v, c] = [(f[m].mean(), f[m].min()) for m in (~era, era)] + [(f.mean(), f.min())]
            print(f"{v:5s}{NAMES[v]:24s} {c:.0%}: {len(f)} cases, average {f.mean():.2f}x, middle {np.median(f):.2f}x, winners {(f > 1).mean():.0%}, worst {f.min():.2f}x | before 2010 {f[~era].mean():.2f}x worst {f[~era].min():.2f}x, after {f[era].mean():.2f}x worst {f[era].min():.2f}x")
            if c == .8: print("      " + " ".join(f"{z[0].date().strftime('%b%y')}:{z[1]:.2f}x(low {z[2]:.2f})" + ("open" if z[4] else "") for z in x))
    for v in list(NAMES)[1:]: a = [all(res[v, .8][e][k] > res["base", .8][e][k] for k in (0, 1)) for e in (0, 1)]; b = [res[v, c][2][0] > res["base", c][2][0] for c in (.7, .9)]; print(v, NAMES[v], "eras", a, "other levels", b, "BETTER" if all(a + b) else "no")
    print("now: price", round(p[-1] / H[-1] - 1, 3), "from the high;", "50-day at", round(F[-1] / p[-1] - 1, 3), "and 200-day at", round(S[-1] / p[-1] - 1, 3), "relative to the price")
