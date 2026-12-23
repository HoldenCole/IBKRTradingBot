"""Entry 147 chart: what each share sold below the 200-day average does to return, crashes and lag.

    python3 -m research.guard_share returns.pkl && python3 -m research.guard_share_chart returns.pkl
"""
import sys

import numpy as np, pandas as pd
from research.fast_crash import FALLS, fall, yr
from research.guard_share import LIVE, N, SHARES
from research.portfolio_charts import AQUA, BLUE, INK, MUTE, OUT, RED, YELLOW, FuncFormatter, bare, plt
from research.sell_triggers import stats

T = (("VAGG", "Very Aggressive", RED), ("AGG", "Aggressive", BLUE), ("MOD", "Moderate", YELLOW), ("CONS", "Conservative", AQUA))

if __name__ == "__main__":
    R = pd.read_pickle(sys.argv[1]); m = N[1]
    P = (("Return a year since 2007", lambda t, s: stats(R[t, m, s, 0])["CAGR"] * 100, (0, 41)),
         ("Average loss in four fast crashes (1987, 1998, late 2018, 2020)", lambda t, s: np.mean([fall(R[t, N[x[0] >= "2007"], s, 0], *x) for x in FALLS]) * 100, (-48, 0)),
         ("Worst year since 2007 against never selling, in points", lambda t, s: (yr(R[t, m, s, 0]) - yr(R[t, m, 0, 0])).min() * 100, (-31, 2)))
    fig, ax = plt.subplots(3, 1, figsize=(9, 12.5)); fig.subplots_adjust(.08, .085, .79, .885, hspace=.36)
    fig.text(.08, .977, "How much to sell when the S&P 500 is below its line", fontsize=17, fontweight="bold", va="top"); fig.text(.08, .948, "Selling more softens crashes but trails more in some years. Return barely moves. Dots show the setting now.", fontsize=11, color=MUTE, va="top")
    for i, (a, (title, f, lim)) in enumerate(zip(ax, P)):
        bare(a, title, "y"); a.set_ylim(*lim); a.set_xlim(0, 100); a.set_xticks(range(0, 101, 10)); a.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%")); a.yaxis.set_major_formatter(FuncFormatter(lambda v, _, i=i: f"{v:.0f}" + ("" if i == 2 else "%")))
        ends = []
        for t, name, c in T:
            y = [f(t, s) for s in SHARES]; a.plot(SHARES, y, color=c, lw=2.2, zorder=3); a.plot([LIVE[t]], [y[LIVE[t] // 10]], "o", ms=9, color=c, mec="white", mew=1.4, zorder=5, clip_on=False); ends.append((y[-1], name)); print(title[:20], t, [round(v, 1) for v in y])
        at, gap = [], (lim[1] - lim[0]) * .062
        for v, name in sorted(ends): at.append(max(v, at[-1] + gap) if at else v); a.annotate(name, (100, v), (103.5, at[-1]), va="center", fontsize=11, color=INK, annotation_clip=False, arrowprops={"arrowstyle": "-", "color": "#b5b5b5", "lw": .8, "shrinkA": 1, "shrinkB": 5})
    ax[2].set_xlabel("Share of the portfolio moved to its defensive holdings", fontsize=11, color=MUTE, labelpad=8)
    fig.text(.08, .017, "To 21 December 2026. Past prices replayed, after trading costs, before tax. Every switch made at the close.\nIndex and fund stand-ins before 2007.", fontsize=9.3, color=MUTE); fig.savefig(OUT / "how_much_to_sell.png", dpi=200, facecolor="white")
