"""One wide chart of the four portfolios with the live daily guard, against the S&P 500.

    python3 -m research.four_portfolios_chart          # add --old for 1987 to 2006
"""
import sys

import pandas as pd
from research import half_guard as h
from research.fast_crash import sim
from research.portfolio_charts import AQUA, BLUE, INK, MUTE, OUT, RED, YELLOW, FixedLocator, FuncFormatter, NullLocator, bare, md, plt, usd
from research.sell_triggers import stats
from research import steps
from src.portfolio.daily_guard import GUARDED
from src.portfolio.matrix import STEPPED

ROWS = (("VAGG", "Very Aggressive", RED), ("AGG", "Aggressive", BLUE), ("MOD", "Moderate", YELLOW), ("SPX", "S&P 500", "#8a8a8a"), ("CONS", "Conservative", AQUA))

def draw(R, old, title, sub, note, file, facts=None, start=None, ylim=None, rows=ROWS, shade=(), last=None):
    """R: daily returns by portfolio. facts: {portfolio: (end value, return a year, worst fall)} when they are not simply those of R. shade: periods to tint."""
    start = start or pd.Timestamp("1987-02-01" if old else "2007-01-01")
    fig, ax = plt.subplots(figsize=(14, 7.6)); fig.subplots_adjust(.062, .115, .60, .80); fig.text(.062, .955, title, fontsize=24, fontweight="bold", va="top")
    fig.text(.062, .885, sub, fontsize=15, color=MUTE, va="top"); bare(ax, "", "y"); ax.set_yscale("log"); end = {}
    for t, name, c in reversed(rows):
        y = (1 + R[t]).cumprod(); end[t] = facts[t][0] if facts else y.iloc[-1]; w = pd.concat([pd.Series([1.0], index=[start]), y.resample("W").last().iloc[:-1], pd.Series([end[t]], index=y.index[-1:])]); ax.plot(w.index, w, color=c, lw={"SPX": 2.4, "PLAN": 4.2}.get(t, 3 if rows is ROWS else 2.4), zorder={"SPX": 3, "PLAN": 6}.get(t, 4))
        ax.plot([w.index[-1]], [w.iloc[-1]], "o", ms=10, color=c, mec="white", mew=1.4, clip_on=False, zorder=9)
    for x0, x1 in shade: ax.axvspan(x0, x1, color="#efefef", lw=0, zorder=0)
    ax.yaxis.set_major_locator(FixedLocator([1, 3, 10, 30, 100, 300, 1000])); ax.yaxis.set_minor_locator(NullLocator()); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: usd(v))); ax.set_xlim(start, R["AGG"].index[-1]); ax.set_ylim(*(ylim or ((.42, 330) if old else (.4, 1150))))
    ax.set_xticks([pd.Timestamp(y, 1, 1) for y in (range(1988, 2007, 3) if old else range(2007 if start < pd.Timestamp("2007-01-02") else 2008, 2027, 3))]); ax.xaxis.set_major_formatter(md.DateFormatter("%Y")); ax.tick_params(labelsize=14, pad=6)
    fig.canvas.draw(); inv = fig.transFigure.inverted(); at = {t: inv.transform(ax.transData.transform((ax.get_xlim()[1], end[t])))[1] for t, *_ in rows}; order = [t for t, *_ in rows]; pos = dict(at)
    order.sort(key=lambda t: -at[t])
    for i in range(1, len(order)): pos[order[i]] = min(pos[order[i]], pos[order[i - 1]] - .068)
    X = (.622, .79, .885, .975); top = pos[order[0]] + .06; info = {t: (n, c) for t, n, c in rows}
    for x, lab, ha in zip(X[1:], (last or ("End of 2006" if old else "Now worth"), "A year", "Worst fall"), ("right",) * 3): fig.text(x, top, lab, fontsize=13, color=MUTE, ha=ha, va="center")
    for t in order:
        s = stats(R[t]); r, f = facts[t][1:] if facts else (s["CAGR"], s["maxDD"]); y = pos[t]; fig.add_artist(plt.Line2D([.603, .618], [at[t], y], color="#b5b5b5", lw=1)); b = "bold" if t == "PLAN" else "semibold" if t != "SPX" else "normal"
        fig.text(X[0], y, info[t][0], fontsize=15, fontweight=b, va="center"); vals = (f"${end[t]:,.0f}" if end[t] >= 10 else f"${end[t]:.2f}", f"{r * 100:.1f}%", f"{f * 100:.0f}%")
        for x, v in zip(X[1:], vals): fig.text(x, y, v, fontsize=15, fontweight=b, ha="right", va="center")
        print(info[t][0], vals)
    fig.text(.062, .025, note, fontsize=12, color=MUTE); fig.savefig(OUT / file, dpi=170, facecolor="white"); plt.close(fig)


if __name__ == "__main__":
    old = "--old" in sys.argv; m = "1987-2006" if old else "2007-2026"; h.ERA = h.load(); steps.prepare(h.ERA, (m,)); R = {t: steps.run((t, m, "P1", 0))[1] if t in STEPPED else sim(h.ERA[t, m], "A", half=s) for t, s in GUARDED.items()}; R["SPX"] = h.ERA["AGG", m]["rets"]["VFINX" if old else "SPY"].reindex(R["AGG"].index).fillna(0.0)
    if old: R = {t: x.loc[:"2006"] for t, x in R.items()}
    draw(R, old, "What $1 invested in February 1987 was worth at the end of 2006" if old else "What $1 invested in January 2007 is worth now", "All four portfolios with the current rules, against the S&P 500",
         ("Index and fund stand-ins, because most of these ETFs did not exist yet. " if old else "To 21 December 2026. ") + "Each gridline is about 3 times the one below. " + ("After trading costs, before tax." if old else "Past prices replayed, after trading costs, before tax."), "four_portfolios_1987_2006.png" if old else "four_portfolios.png")
    print(pd.DataFrame({t: ((1 + r).groupby(r.index.year).prod() - 1) * 100 for t, r in R.items()}).round(0).astype(int).loc[[1987, 1990, 1998, 2000, 2001, 2002, 2003] if old else [2008, 2020, 2022, 2025, 2026]].to_string())
    y = pd.DataFrame({t: (1 + r).cumprod() for t, r in R.items()})
    for t in ("CONS", "MOD", "AGG", "VAGG"): print(t, "last behind the S&P 500", (y[t] < y.SPX)[lambda x: x].index[-1].date(), "| last below $1", (y[t] < 1)[lambda x: x].index[-1].date(), "| low", round(y[t].min(), 2))
