"""Line charts for entry 160: AGG with the daily rule as it is, with half moved out, and with the Nasdaq-100 watched too.

    python3 -m research.guard_share_charts <cache file>
"""
import os
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from matplotlib.ticker import FixedLocator, NullLocator
from research import half_guard as h, nasdaq_guard as ng, timing as t
from research.portfolio_charts import BLUE, INK, MUTE, OUT, RED, YELLOW, plt

N, KS = t.N, ng.KS
LINES = (("N1", "25%, S&P 500 or Nasdaq", YELLOW, 2.0), ("now", "25%, S&P 500 (now)", BLUE, 2.4), ("S2", "50%, S&P 500", RED, 2.4))
NOTE = "Aggressive, average of eight trading days in the month. After trading costs, before tax. Before 2007 it uses index and mutual fund stand-ins."


def returns(path):
    if not os.path.exists(path):
        from research.swing.data import fetch_ohlc
        t.ERA = h.load(); c = t.ERA["AGG", N[0]]["c"]; q = fetch_ohlc("^NDX", "1985-10-01")["close"].dropna().reindex(c.index).ffill(); u = ng.under(c); t.LEVEL = {"now": u, "S2": 2 * u, "N1": ng.V["N1"](c, q), "full": u * 0 + 1}
        with get_context("fork").Pool(4) as p: X = dict(p.map(ng.job, [(n, k) for n in N for k in KS], chunksize=1))
        first = {n: max(X[n, k]["now", "AGG"].index[0] for k in KS) for n in N}; pd.to_pickle({n: pd.DataFrame({v: pd.concat([X[n, k][v, "AGG"].loc[first[n]:] for k in KS], axis=1).mean(axis=1) for v in ("now", "S2", "N1")}) for n in N}, path)
    D = pd.read_pickle(path); return {N[0]: D[N[0]].loc[:"2006-12-31"], N[1]: D[N[1]].loc["2007-01-01":]}


def page(title, sub, rows, cols, size, top, **kw):
    fig, axs = plt.subplots(rows, cols, figsize=size, squeeze=False, **kw); H = size[1]; y = lambda inch: 1 - inch / H; fig.text(.045, y(.35), title, fontsize=25, fontweight="bold", va="top"); fig.text(.045, y(.95), sub, fontsize=15, color=MUTE, va="top"); x = .045
    for _, lab, col, _ in LINES[::-1]: fig.add_artist(plt.Line2D([x, x + .022], [y(1.62)] * 2, color=col, lw=4)); fig.text(x + .028, y(1.62), lab, fontsize=15, va="center"); x += .05 + .0082 * len(lab)
    fig.text(.045, .22 / H, NOTE, fontsize=12, color=MUTE); fig.subplots_adjust(.045, .8 / H, .985, y(top))
    for ax in axs.flat: ax.grid(axis="y", color="#e6e6e6", lw=1); ax.set_axisbelow(True); ax.tick_params(labelsize=13, length=0); [s.set_visible(False) for s in ax.spines.values()]
    return fig, axs


def save(fig, name): fig.savefig(OUT / name, dpi=150, facecolor="white"); plt.close(fig)


if __name__ == "__main__":
    D = returns(sys.argv[1]); fall = lambda r: (lambda q: q / q.cummax().clip(lower=1) - 1)((1 + r).cumprod())
    for n in N: print(n, {v: (f"{(1 + r).prod() ** (252 / len(r)) - 1:+.1%}", f"{fall(r).min():.0%}", str(fall(r).idxmin().date()), f"$100 to {100 * (1 + r).prod():,.0f}") for v, r in D[n].items()})
    fig, axs = page("Growth and falls", "Top: what $100 became, on a scale where equal steps are equal percentage gains. Bottom: how far below its last high", 2, 2, (16, 9.6), 2.65, gridspec_kw={"height_ratios": [1.25, 1]}); fig.subplots_adjust(wspace=.09, hspace=.24)
    for j, n in enumerate(N):
        for v, _, col, lw in LINES: q = 100 * (1 + D[n][v]).cumprod(); axs[0, j].plot(q, color=col, lw=lw); axs[1, j].plot(100 * fall(D[n][v]), color=col, lw=lw * .75)
        a = axs[0, j]; a.set_yscale("log"); a.yaxis.set_major_locator(FixedLocator([100, 300, 1000, 3000, 10000])); a.yaxis.set_minor_locator(NullLocator()); a.yaxis.set_major_formatter(lambda x, _: f"${x / 1000:.0f}k" if x >= 1000 else f"${x:.0f}"); a.set_ylim(70, 13000); a.set_title(n.replace("-", " to "), fontsize=18, fontweight="semibold", loc="left", pad=10); b = axs[1, j]; b.set_ylim(-45, 1); b.yaxis.set_major_formatter(lambda x, _: f"{x:.0f}%"); [z.margins(x=.005) for z in (a, b)]
    save(fig, "guard_share_growth.png")
    fig, axs = page("Ahead of or behind the current rule", "How much more or less money each version has than the current rule. Rising means pulling ahead. Month by month", 1, 2, (16, 7.4), 2.65, sharey=True); fig.subplots_adjust(wspace=.07)
    for j, n in enumerate(N):
        ax = axs[0, j]; q = (1 + D[n]).cumprod().resample("ME").last(); ax.set_yticks([-5, 0, 5, 10]); ax.axhline(0, color=BLUE, lw=3); ax.set_title(n.replace("-", " to "), fontsize=18, fontweight="semibold", loc="left", pad=10); ax.margins(x=.005); ax.yaxis.set_major_formatter(lambda x, _: f"{x:+.0f}%" if x else "0%")
        for v, _, col, lw in LINES:
            if v != "now": z = 100 * (q[v] / q["now"] - 1); ax.plot(z, color=col, lw=2.6); print(n, v, "ahead of now at the end", round(z.iloc[-1], 1), "low", round(z.min(), 1), "high", round(z.max(), 1))
    save(fig, "guard_share_difference.png")
    fig, axs = page("The crash years up close", "What $100 at the start of each window became, using what the backtest held at the time", 1, 5, (16, 7), 2.65, sharey=True); fig.subplots_adjust(wspace=.09)
    for ax, (lab, a, b) in zip(axs[0], (("1987", "1987-07-31", "1988-06-30"), ("2000", "2000-02-29", "2001-02-28"), ("2008", "2008-06-30", "2009-06-30"), ("2020", "2020-01-31", "2020-12-31"), ("2022", "2021-12-31", "2022-12-31"))):
        r = pd.concat(D.values()).loc[a:b].iloc[1:]; q = 100 * (1 + r).cumprod(); x = np.arange(len(q) + 1) / 21; print(lab, {v: (f"low {q[v].min():.0f}", f"end {q[v].iloc[-1]:.0f}", f"fall {fall(r[v]).min():.0%}") for v in q})
        for v, _, col, lw in LINES: ax.plot(x, np.r_[100, q[v]], color=col, lw=lw)
        ax.axhline(100, color="#9a9a9a", lw=1, zorder=0); s = pd.Timestamp(a) + pd.offsets.MonthBegin(1); ax.set_title(lab, fontsize=18, fontweight="semibold", loc="left", pad=10); ax.set_xticks([0, 3, 6, 9]); ax.set_xticklabels([(s + pd.DateOffset(months=m)).strftime("%b") for m in (0, 3, 6, 9)]); ax.yaxis.set_major_formatter(lambda v, _: f"${v:.0f}"); ax.margins(x=.01)
    save(fig, "guard_share_crashes.png")
