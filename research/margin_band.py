"""Entry 172, implementation check: the 20% loan in the 200-week window, reset only when it drifts out of a band instead of every month.

    python3 -W ignore -m research.margin_band <weights file from research.after_tax_days>
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
import research.margin as m
from research.margin import *

m.SIZES = (.2,); m.WHEN = {"W": "200-week window"}; m.BUY = {}; monthly = m.borrow; BAND = None; COUNT = []


def banded(want, r, rb, rate, req, reqb, month, tr):
    if BAND is None: return monthly(want, r, rb, rate, req, reqb, month, tr)
    lo, hi = BAND; n, p = want.shape; out = np.empty((n, p)); L, B, use, old = (np.zeros(p) for _ in range(4)); num = np.zeros(p)
    for i in range(n):
        ch = (want[i] != old) | (want[i] == .2) & ((L < lo) | (L > hi)); num += ch; old = want[i]; c = np.where(ch, COST * np.abs(want[i] - B), 0.0); L = np.where(ch, want[i], L); B = np.where(ch, want[i], B)
        g = (1 - B + L) * r[i] + B * rb[i] - L * rate[i] - c; out[i] = g; B = B * (1 + rb[i]) / (1 + g); L = L * (1 + rate[i]) / (1 + g); use = np.maximum(use, (1 - B + L) * req[i] + B * reqb[i])
    use[0] = use[0] + 1000 * num[0]; return out, use


if __name__ == "__main__":
    m.X = pd.read_pickle(sys.argv[1]); m.F = spx(closes()); m.RF = {n: (q.load_all()[i] / 100 / 252).ffill().dropna() for n, q, i in ((N[0], x.P, "IRX"), (N[1], x.E, "^IRX"))}; m.Y10 = pd.read_csv("research/cache/tnx.csv", index_col=0, parse_dates=True).iloc[:, 0].dropna() / 100; m.borrow = banded; rng = np.random.default_rng
    class R:                                                    # the 500 shifts are not needed here
        def integers(self, a, b, c): return rng(0).integers(a, b, 1)
    m.np.random.default_rng = lambda s: R(); Z = [(n, k) for n in N for k in KS]
    for b in (None, (.17, .25), (.15, .30), (.10, .40)):
        BAND = b
        with get_context("fork").Pool(4) as p: O = dict(p.imap_unordered(job, Z))
        for key in ("me", "late"): print("monthly" if b is None else f"band {b[0]:.0%} to {b[1]:.0%}", key, " | ".join("{:+.1%} / {:.1%} / {:.2f}".format(*np.mean([O[n, k]["W", .2][key] for k in KS], axis=0)) for n in N), "" if b is None else f"changes {[int(np.mean([O[n, k]['W', .2]['use'] // 1000 for k in KS])) for n in N]}, margin at worst {[round(float(max(O[n, k]['W', .2]['use'] % 1000 for k in KS)), 2) for n in N]}")
