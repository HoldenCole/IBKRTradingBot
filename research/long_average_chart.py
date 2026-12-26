"""Wide line chart: the S&P 500 with its 200-week and 200-month averages since 1995.

    python3 -m research.long_average_chart <file from research.long_average> [output png]
"""
import sys

import numpy as np, pandas as pd
from matplotlib.ticker import FixedLocator, NullLocator
from research.portfolio_charts import BLUE, GRID, MUTE, OUT, RED, YELLOW, FuncFormatter, plt

X = pd.read_pickle(sys.argv[1]); c, L = (X[k].loc["1995":].groupby(X[k].loc["1995":].index.to_period("W-FRI")).tail(1) for k in ("c", "L"))
fig, ax = plt.subplots(figsize=(16.5, 8.2)); fig.subplots_adjust(.055, .115, .835, .8)
fig.text(.055, .955, "The S&P 500 and its long-term averages", fontsize=24, fontweight="bold", va="top"); fig.text(.055, .888, "Every fall of 20% or more since 2000 reached the 200-week line. In 2000-02 and 2008 the S&P kept falling well past it.", fontsize=15, color=MUTE, va="top")
for y, n, k, w in ((c, "S&P 500", BLUE, 2.2), (L.week, "200-week average", RED, 2.6), (L.month, "200-month average", YELLOW, 2.6)):
    ax.plot(y.index, y.values, color=k, lw=w, zorder=5 if n == "S&P 500" else 6); ax.plot(y.index[-1:], y.values[-1:], "o", ms=9, color=k, mec="white", mew=1.3, zorder=8, clip_on=False); ax.annotate(f"{n}\n{y.iloc[-1]:,.0f}" + ("" if n == "S&P 500" else f"  ({y.iloc[-1] / c.iloc[-1] - 1:.0%} from here)"), (y.index[-1], y.iloc[-1]), xytext=(14, {"S&P 500": 12, "200-week average": -10}.get(n, 0)), textcoords="offset points", va="center", fontsize=13, fontweight="semibold", annotation_clip=False)
for d, y, t in (("2002-10-09", 455, "2002 low: 38% under\nthe 200-week line"), ("2009-03-09", 540, "2009 low: 48% under it, and\n33% under the 200-month"), ("2020-03-20", 1420, "2020: 15% under"), ("2022-10-14", 2750, "2022: 1% under")):
    i = c.index.get_indexer([pd.Timestamp(d)], method="nearest")[0]; ax.plot(c.index[i], c.iloc[i], "o", ms=9, color="#222", mec="white", mew=1.3, zorder=9); ax.annotate(t, (c.index[i], c.iloc[i]), xytext=(c.index[i], y), ha="center", va="top", fontsize=12.5, zorder=10, bbox=dict(fc="white", ec="none", pad=1.5), arrowprops=dict(arrowstyle="-", color="#999", lw=1))
ax.set_yscale("log"); ax.set_ylim(360, 9500); ax.set_xlim(c.index[0], c.index[-1]); ax.yaxis.set_major_locator(FixedLocator([500, 1000, 2000, 4000, 8000])); ax.yaxis.set_minor_locator(NullLocator()); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}")); ax.grid(axis="y", color=GRID); ax.set_axisbelow(True); ax.tick_params(length=0, labelsize=12.5)
for s in ax.spines.values(): s.set_visible(False)
fig.text(.055, .03, f"Weekly closes to {c.index[-1]:%d %B %Y}, without dividends. Each gridline is a doubling.", fontsize=12, color=MUTE)
fig.savefig(sys.argv[2] if len(sys.argv) > 2 else OUT / "long_average.png", dpi=170, facecolor="white")
