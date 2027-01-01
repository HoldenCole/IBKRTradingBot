"""Wide line chart: the 2000 bust replayed on today's rules, from January's portfolio and from 100% QLD.

    python3 -m research.like_2000_chart <file from research.like_2000> [dollars] [output png]
"""
import sys

import numpy as np, pandas as pd
from matplotlib.ticker import FixedLocator
from research.portfolio_charts import AQUA, BLUE, GRID, MUTE, OUT, RED, YELLOW, FuncFormatter, plt

X = pd.read_pickle(sys.argv[1]); base = float(sys.argv[2]) if len(sys.argv) > 2 else 100.0; LAGS = (0, 5, 10, 15); H = 21 * 24
ROWS = (("AGG", "Aggressive", BLUE), ("HALF", "Half and half", "#6a5acd"), ("MOD", "Moderate", YELLOW), ("VAGG", "Very Aggressive", RED), ("SPY", "S&P 500", "#8a8a8a"))
f = lambda x: np.r_[1, (1 + x).cumprod().values[:H]]
curve = lambda o, b: .5 * f(o.AGG) + .5 * f(o.MOD) if b == "HALF" else f(o[b])
fig, axs = plt.subplots(1, 2, figsize=(16.5, 7.8), sharey=True); fig.subplots_adjust(.058, .125, .83, .775, wspace=.52)
fig.text(.058, .955, "If the 2000 tech bust happened again", fontsize=24, fontweight="bold", va="top"); fig.text(.058, .885, f"What ${base:,.0f} would be worth over two years with today's rules running. It all depends on when it starts.", fontsize=15, color=MUTE, va="top")
for ax, u, t in zip(axs, (0, 1), ("It starts in January: 60% Growth, 40% Deflation", "It starts after a rally: back to 100% QLD")):
    x = np.arange(H + 1) / 21; end = {}
    for b, n, c in ROWS: y = base * np.exp(np.mean([np.log(curve(X[l, u, 0][0], b)) for l in LAGS], axis=0)); ax.plot(x, y, color=c, lw=3 if b != "SPY" else 2.4, zorder=5 if b != "SPY" else 4); end[b] = y[-1]; ax.plot(x[-1:], y[-1:], "o", ms=9, color=c, mec="white", mew=1.3, zorder=8, clip_on=False)
    o = sorted(ROWS, key=lambda r: -end[r[0]]); pos = {}; gap = base * .062; prev = np.inf
    for b, n, c in o: pos[b] = min(end[b], prev - gap); prev = pos[b]
    for b, n, c in ROWS: ax.plot([24.15, 24.8], [end[b], pos[b]], color="#b5b5b5", lw=1, clip_on=False); ax.text(25, pos[b], f"{n} ${end[b]:,.0f}" if base < 1000 else f"{n} ${round(end[b], -2):,.0f}", fontsize=12.5, va="center", fontweight="semibold" if b != "SPY" else "normal", clip_on=False)
    ax.set_title(t, loc="left", fontsize=15, fontweight="semibold", pad=10); ax.axhline(base, color="#555", lw=1.1, zorder=3); ax.set_xlim(0, 24); ax.set_ylim(0, base * 1.3); ax.xaxis.set_major_locator(FixedLocator([0, 6, 12, 18, 24])); ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "Start" if v == 0 else f"{v:.0f} months")); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:,.0f}")); ax.grid(axis="y", color=GRID); ax.set_axisbelow(True); ax.tick_params(length=0, labelsize=12.5, labelleft=u == 0)
    for s in ax.spines.values(): s.set_visible(False)
fig.text(.058, .03, "Real daily moves from 24 March 2000 on, applied to today's prices. Average of four start dates, after trading costs, before tax. Older funds stand in for today's ETFs.", fontsize=12, color=MUTE)
fig.savefig(sys.argv[3] if len(sys.argv) > 3 else OUT / "like_2000.png", dpi=170, facecolor="white")
