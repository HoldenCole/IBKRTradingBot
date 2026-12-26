"""Six small charts on one scale: the typical twelve months of each portfolio in each scenario (entry 162 data).

    python3 -m research.scenario_chart <sweep file> <crashes file> [dollars] [output png]
"""
import sys

import numpy as np, pandas as pd
from research import crash_replay as cr, stress_2027 as s
from research.portfolio_charts import BLUE, GRID, MUTE, OUT, YELLOW, FuncFormatter, plt

X, C = pd.read_pickle(sys.argv[1]), pd.read_pickle(sys.argv[2]); base = float(sys.argv[3]) if len(sys.argv) > 3 else 100.0; K = sorted({k for k, _, _ in X}); n = 253
ROWS = (("AGG", "Aggressive", BLUE), ("HALF", "Half and half", "#6a5acd"), ("MOD", "Moderate", YELLOW), ("SPY", "S&P 500", "#8a8a8a"))
P = {(k, u, b): np.pad(q := s.curve(X[k, 0, u], b), (0, max(0, n - len(q))), mode="edge")[:n] for k in K for u in (0, 1) for b, *_ in ROWS}
sp = {k: (P[k, 0, "SPY"][-1] - 1, s.fall(P[k, 0, "SPY"])) for k in K}
g = {"Steady rise": [k for k in K if sp[k][0] >= .1 and sp[k][1] > -.1], "Rise with a 10% drop on the way": [k for k in K if sp[k][0] >= .1 and sp[k][1] <= -.1], "Going nowhere": [k for k in K if -.1 < sp[k][0] < .1 and sp[k][1] > -.2]}; g["Bear market"] = [k for k in K if not any(k in v for v in g.values())]
crash = {b: [s.curve(C["2000 tech bust", l, 1], b)[:n] for l in cr.LAGS] for b, *_ in ROWS}; typ = lambda z: np.exp(np.mean(np.log(z), axis=0))
panels = [(f"{t}: {len(k) / len(K):.0%} of the time", {b: typ([P[a, 0, b] for a in k]) for b, *_ in ROWS}) for t, k in g.items()] + [("2000 bust right after a rally: rare", {b: typ(z) for b, z in crash.items()}), ("All 156 stretches together", {b: typ([P[a, 0, b] for a in K]) for b, *_ in ROWS})]
fig, axs = plt.subplots(2, 3, figsize=(18, 9.8), sharex=True, sharey=True); fig.subplots_adjust(.05, .09, .885, .83, wspace=.66, hspace=.33); fig.text(.05, .965, "Which portfolio wins depends on the year", fontsize=24, fontweight="bold", va="top"); fig.text(.05, .91, f"What ${base:,.0f} typically became over twelve months in each scenario. Same scale in every chart.", fontsize=15, color=MUTE, va="top")
lo, hi = base * .3, base * 1.42
for ax, (t, q) in zip(axs.flat, panels):
    x = np.arange(n) / 21; end = {b: base * v[-1] for b, v in q.items()}; o = sorted(ROWS, key=lambda r: -end[r[0]]); gap = (hi - lo) * .085; pos = {}; prev = np.inf
    for b, *_ in o: pos[b] = min(end[b], prev - gap); prev = pos[b]
    up = (sum(pos.values()) - sum(end.values())) / 4; pos = {b: v - up for b, v in pos.items()}
    for b, name, c in ROWS: ax.plot(x, base * q[b], color=c, lw=3 if b != "SPY" else 2.2, zorder=5 if b != "SPY" else 4); ax.plot(x[-1:], [end[b]], "o", ms=7, color=c, mec="white", mew=1.1, zorder=8, clip_on=False); ax.plot([12.15, 12.6], [end[b], pos[b]], color="#b5b5b5", lw=1, clip_on=False); ax.text(12.75, pos[b], f"{name} ${round(end[b], -2) if base >= 1000 else end[b]:,.0f}", fontsize=11.5, va="center", fontweight="semibold" if b != "SPY" else "normal", clip_on=False)
    ax.set_title(t, loc="left", fontsize=14, fontweight="semibold", pad=9); ax.axhline(base, color="#555", lw=1.1, zorder=3); ax.set_xlim(0, 12); ax.set_ylim(lo, hi); ax.set_xticks([0, 4, 8, 12], ["Start", "4", "8", "12 months"]); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:,.0f}")); ax.grid(axis="y", color=GRID); ax.set_axisbelow(True); ax.tick_params(length=0, labelsize=11.5, labelbottom=True)
    for z in ax.spines.values(): z.set_visible(False)
    print(t, {b: round(v[-1] - 1, 3) for b, v in q.items()})
fig.text(.05, .02, "First four and the last: 23 December's position carried through 156 past stretches since 1987. The 2000 chart starts from Aggressive at 100% QLD. After costs, before tax.", fontsize=11.5, color=MUTE); fig.savefig(sys.argv[4] if len(sys.argv) > 4 else OUT / "scenarios_2027.png", dpi=160, facecolor="white")
e = {b: np.array([P[k, 0, b][-1] for k in K]) for b, *_ in ROWS}; c = {b: np.array([z[-1] for z in crash[b]]) for b in crash}
for v in ("MOD", "HALF"): print("Aggressive ends ahead of", v, f"{(e['AGG'] > e[v]).mean():.0%}", "by scenario", {t: f"{np.mean([P[k, 0, 'AGG'][-1] > P[k, 0, v][-1] for k in ks]):.0%}" for t, ks in g.items()})
for w, f in (("average money", np.mean), ("typical growth", lambda z: np.mean(np.log(z)))):
    a, m = f(e["AGG"]) - f(e["MOD"]), f(c["AGG"]) - f(c["MOD"]); h, k2 = f(e["HALF"]) - f(e["MOD"]), f(c["HALF"]) - f(c["MOD"]); print(w, {b: round(float(f(e[b])), 3) for b in e}, f"Moderate is better than Aggressive once a 2000-after-a-rally year is likelier than {a / (a - m):.0%}, than half and half {h / (h - k2):.0%}")
F = {b: np.array([s.fall(P[k, 1, b]) for k in K]) for b, *_ in ROWS}; print("from 100% QLD, share of stretches with a fall over 50%", {b: f"{(v < -.5).mean():.1%}" for b, v in F.items()}, [k for k, v in zip(K, F["AGG"]) if v < -.5])
