"""Two wide charts of the crash replay (entry 159).

    python3 -m research.crash_replay_chart <file saved by research.crash_replay>
"""
import sys
import numpy as np, pandas as pd
from research.portfolio_charts import BLUE, MUTE, OUT, RED, plt

ROWS = (("QQQ", "QQQ, just held", "#8a8a8a", 2.2), ("VAGG", "Very Aggressive", RED, 2.8), ("AGG", "Aggressive", BLUE, 3.2)); NAME = {"1987": "1987", "2000-02": "2000", "2008": "2008", "2020": "2020", "2022": "2022"}

if __name__ == "__main__":
    X = pd.read_pickle(sys.argv[1])
    for u, f, title, sub in ((0, "crash_replay_january.png", "If a past crash started in January 2027", "$100 in the January portfolio, then the real daily moves of each crash, with every rule running"), (1, "crash_replay_after_rally.png", "If the market rallied first, then crashed", "$100 once Aggressive is back to 100% QLD after a 12% rally, then the real daily moves of each crash")):
        fig, axs = plt.subplots(1, 5, figsize=(16, 7.2), sharey=True); fig.subplots_adjust(.05, .13, .985, .70, wspace=.09); fig.text(.05, .955, title, fontsize=25, fontweight="bold", va="top"); fig.text(.05, .875, sub, fontsize=15, color=MUTE, va="top")
        for ax, k in zip(axs, NAME):
            o = X[k, 0, u][0].iloc[:252]
            for c, _, col, lw in ROWS: y = np.r_[100, 100 * (1 + o[c]).cumprod()]; ax.plot(np.arange(len(y)) / 21, y, color=col, lw=lw, solid_capstyle="round")
            ax.axhline(100, color="#9a9a9a", lw=1, zorder=0); ax.set_title(NAME[k], fontsize=19, fontweight="semibold", loc="left", pad=10); ax.set_xlim(0, 12); ax.set_xticks([0, 3, 6, 9]); ax.tick_params(labelsize=13, length=0); ax.grid(axis="y", color="#e6e6e6", lw=1); ax.set_axisbelow(True); [s.set_visible(False) for s in ax.spines.values()]
        axs[0].set_ylim(10, 165); axs[0].set_yticks([25, 50, 75, 100, 125, 150]); axs[0].yaxis.set_major_formatter(lambda v, _: f"${v:.0f}"); x = .05
        for c, lab, col, lw in ROWS[::-1]: fig.add_artist(plt.Line2D([x, x + .022], [.795, .795], color=col, lw=4)); fig.text(x + .028, .795, lab, fontsize=15, va="center"); x += .045 + .0085 * len(lab)
        fig.text(.5, .062, "Months after the peak", fontsize=14, color=MUTE, ha="center"); fig.text(.05, .02, "1987 and 2000 use index and mutual fund stand-ins. After trading costs, before tax. The crash starts on the first trading day" + (" of January." if not u else " after a three-month rally."), fontsize=12, color=MUTE); fig.savefig(OUT / f, dpi=150, facecolor="white"); plt.close(fig)
