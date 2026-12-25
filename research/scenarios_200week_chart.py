"""Wide chart: the four portfolios through five falls to the 200-week average and the year after, from January's holdings.

    python3 -m research.scenarios_200week_chart <file from research.scenarios_200week> [output png]
"""
import sys

import numpy as np, pandas as pd
from research import crash_replay as cr
from research.four_portfolios_chart import ROWS
from research.portfolio_charts import MUTE, OUT, plt
from research.way_down import FALLS

X = pd.read_pickle(sys.argv[1]); NAME = {"1990": "1990", "2000-01": "2000 to 2002", "2007-08": "2007 to 2009", "2020": "2020", "2022": "2022"}; R = [(("SPY" if k == "SPX" else k), n, c) for k, n, c in ROWS]
fig, axs = plt.subplots(1, 5, figsize=(17.5, 7.6), sharey=True); fig.subplots_adjust(.045, .12, .985, .715, wspace=.09)
fig.text(.045, .96, "If the S&P 500 falls to its 200-week average", fontsize=24, fontweight="bold", va="top"); fig.text(.045, .89, "$100 from the market high, starting with January 2027's holdings. The dashed line marks the day the S&P touched the 200-week average.", fontsize=15, color=MUTE, va="top")
for a, (k, (_, b)) in zip(axs, FALLS.items()):
    for t, n, c in R:
        q = 100 * np.mean([np.r_[1, (1 + X[k, l, 0][t]).cumprod().values] for l in cr.LAGS], axis=0); d = X[k, 0, 0].index; i = d.searchsorted(pd.Timestamp(b)) + 1; a.plot(np.arange(len(q)) / 21, q, color=c, lw=1.8 if t == "SPY" else 2.6, label=n, zorder=3 if t == "SPY" else 4)
    a.axvline(i / 21, color="#555", ls=(0, (4, 3)), lw=1.2, zorder=1); a.axhline(100, color="#9a9a9a", lw=1, zorder=0); a.set_yscale("log"); a.set_ylim(41, 285); a.set_yticks([50, 75, 100, 150, 200, 250], ["$50", "$75", "$100", "$150", "$200", "$250"]); a.minorticks_off(); a.set_title(NAME[k], fontsize=18, fontweight="semibold", loc="left", pad=8); a.set_xlim(0, (len(q) - 1) / 21); a.set_xticks(range(0, int(len(q) / 21) + 1, 6)); a.set_xlabel("months from the high", fontsize=12, color=MUTE); a.grid(axis="y", color="#e6e6e6"); a.set_axisbelow(True); a.tick_params(length=0, labelsize=12.5); [s.set_visible(False) for s in a.spines.values()]
h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc="upper left", bbox_to_anchor=(.037, .85), ncol=5, frameon=False, fontsize=14.5, handlelength=1.6, columnspacing=2)
fig.savefig(sys.argv[2] if len(sys.argv) > 2 else OUT / "scenarios_200week.png", dpi=150, facecolor="white")
