"""AGG built up from the S&P 500 one piece at a time. python3 -m research.why_steep_chart <file from research.why_steep>"""
import sys

import pandas as pd
from matplotlib.ticker import FixedLocator, NullLocator
from research.portfolio_charts import AQUA, BLUE, MUTE, OUT, YELLOW, plt

ROWS = (("AGG", "Aggressive: also borrow, 2x Nasdaq", BLUE), ("Nasdaq without borrowing", "Then use the Nasdaq", YELLOW), ("S&P 500 without borrowing", "Add our switching rules", AQUA), ("S&P 500 held", "S&P 500, just held", "#8a8a8a"))

if __name__ == "__main__":
    X = pd.read_pickle(sys.argv[1]); fig, axs = plt.subplots(1, 2, figsize=(16, 8), sharey=True); fig.subplots_adjust(.05, .10, .94, .69, wspace=.24)
    fig.text(.05, .965, "Why Aggressive is so much steeper than the S&P 500", fontsize=25, fontweight="bold", va="top"); fig.text(.05, .89, "What $1 became, adding one piece at a time. The number at the end is the return per year", fontsize=15, color=MUTE, va="top"); x = .05
    for _, lab, col in ROWS[::-1]: fig.add_artist(plt.Line2D([x, x + .02], [.80, .80], color=col, lw=4)); fig.text(x + .025, .80, lab, fontsize=14, va="center"); x += .055 + .0074 * len(lab)
    for ax, (n, D) in zip(axs, X.items()):
        for c, _, col in ROWS[::-1]:
            q = (1 + D[c]).cumprod(); w = q.resample("W").last(); r = q.iloc[-1] ** (252 / len(q)) - 1; ax.plot(w, color=col, lw=2.8); ax.annotate(f"{r:.1%}", (w.index[-1], q.iloc[-1]), xytext=(8, 0), textcoords="offset points", fontsize=13, fontweight="semibold", va="center", annotation_clip=False)
        ax.set_yscale("log"); ax.yaxis.set_major_locator(FixedLocator([1, 3, 10, 30, 100])); ax.yaxis.set_minor_locator(NullLocator()); ax.yaxis.set_major_formatter(lambda v, _: f"${v:.0f}"); ax.tick_params(labelsize=13, length=0, labelleft=True); ax.set_ylim(.4, 220); ax.margins(x=.005); ax.grid(axis="y", color="#e6e6e6", lw=1); ax.set_axisbelow(True); [s.set_visible(False) for s in ax.spines.values()]; ax.set_title(n.replace("-", " to "), fontsize=18, fontweight="semibold", loc="left", pad=10)
    fig.text(.05, .025, "Backtest, after trading costs, before tax. Trades on the last day of the month, which was a lucky day. Index and fund stand-ins before 2007.", fontsize=12, color=MUTE); fig.savefig(OUT / "why_steep.png", dpi=150, facecolor="white")
