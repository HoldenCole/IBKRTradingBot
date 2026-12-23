"""Line charts: AGG and VAGG with and without the daily 200-day sell rule, and the four portfolios together.

    python3 -m research.portfolio_charts          # add --mod for the Moderate options of entry 139 only, --old for the four portfolios 1987 to 2006 only

Modern engine, 5 bp a side, price-only S&P 500 for the rule, before tax. Writes reports/charts/*.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as md
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

from research.sell_triggers import E, books, run, stats
from research.swing.data import fetch_ohlc

OUT = Path(__file__).resolve().parents[1] / "reports" / "charts"
INK, MUTE, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, RED, YELLOW, AQUA = "#257de0", "#f47230", "#ec4647", "#f2a600", "#00b894"
plt.rcParams.update({"font.family": "Inter", "font.size": 11, "text.color": INK, "axes.edgecolor": GRID, "xtick.color": MUTE, "ytick.color": MUTE,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "lines.solid_joinstyle": "round", "lines.solid_capstyle": "round"})
usd = lambda v, _=None: f"${v:,.0f}" if v >= 10 or v == int(v) else f"${v:,.2f}"


def data():
    px = E.load_all(); rets, td, act, alt = books(E, px); rets = rets.loc[:td["AGG"].index[-1]]
    if "CASH" not in rets:
        rets = rets.assign(BILLS=(px["^IRX"] / 100 / 252).reindex(rets.index).ffill().fillna(0.0))
    c = fetch_ohlc("^GSPC", "2005-01-01")["close"]; m = c.rolling(200).mean(); inside = (c >= m).where(m.notna()).ffill()
    off = {t: run(rets, act[t], {})[0] for t in ("CONS", "MOD", "AGG", "VAGG")}
    on = {t: run(rets, act[t], {k: v[t] for k, v in alt.items()}, inside, "DEF")[0] for t in ("CONS", "AGG", "VAGG")}
    return off, on, rets["SPY"].loc[off["AGG"].index[0]:]


def bare(ax, title, axis):
    ax.set_title(title, loc="left", fontsize=12.5, fontweight="semibold", pad=10); ax.grid(axis=axis, color=GRID, lw=1); ax.set_axisbelow(True); ax.tick_params(length=0)


def year_bars(ax, title, off, on):
    y = lambda q: ((1 + q).groupby(q.index.year).prod() - 1) * 100
    a, b = y(off), y(on); bare(ax, title, "y")
    ax.bar(a.index - .2, a, .36, color=BLUE, zorder=3); ax.bar(b.index + .2, b, .36, color=ORANGE, zorder=3); ax.axhline(0, color="#9a9a9a", lw=1, zorder=4)
    ax.set_xticks(a.index, [f"'{k % 100:02d}" for k in a.index]); ax.set_xlim(a.index[0] - .6, a.index[-1] + .6); ax.spines["bottom"].set_visible(False)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))


def fall_bars(ax, title, series):
    bare(ax, title, "x"); ax.grid(False); ax.set_xticks([]); ax.spines["bottom"].set_visible(False)
    for i, (lab, q, col, _) in enumerate(series):
        v = stats(q)["maxDD"] * 100; ax.barh(i, -v, .5, color=col); ax.text(-v + .8, i, f"{v:.0f}%", va="center", fontsize=11, color=INK)
    ax.set_yticks(range(len(series)), [x[0] for x in series], color=INK); ax.invert_yaxis(); ax.set_xlim(0, 60)


def panel(ax, title, series, kind, ticks=None):
    """series: (label, returns, color, width). kind: "log" or "lin"."""
    ends = []
    for z, (lab, r, col, w) in enumerate(series):
        y = (1 + r).cumprod()
        ax.plot(y.index, y, color=col, lw=w, zorder=3 + z, label=lab); ends.append((lab, y, col))
    bare(ax, title, "y")
    if kind == "log":
        ax.set_yscale("log"); ax.yaxis.set_major_locator(FixedLocator(ticks)); ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: usd(v)))
    x0, x1 = ends[0][1].index[0], ends[0][1].index[-1]; ax.set_xlim(x0.replace(month=1, day=1), x1)
    ax.xaxis.set_major_locator(md.YearLocator() if (x1 - x0).days < 2000 else FixedLocator([md.date2num(x1.replace(year=k, month=1, day=1)) for k in range(x0.year, x1.year + 1, 3)])); ax.xaxis.set_major_formatter(md.DateFormatter("%Y"))
    for lab, y, col in ends:
        ax.plot([x1], [y.iloc[-1]], "o", ms=6.5, color=col, mec="white", mew=.8, clip_on=False, zorder=9)
    return ends


def end_labels(ax, ends, text, gap):
    """Labels right of the line ends, pushed at least `gap` (axes units) apart, with a thin leader."""
    inv = ax.transAxes.inverted(); pos = sorted(((inv.transform(ax.transData.transform((md.date2num(y.index[-1]), y.iloc[-1])))[1], lab, y) for lab, y, _ in ends), key=lambda p: p[0])
    at = [p[0] for p in pos]
    for _ in range(200):
        for i in range(len(at) - 1):
            d = gap - (at[i + 1] - at[i])
            if d > 0: at[i] -= d / 2; at[i + 1] += d / 2
    for (y0, lab, y), y1 in zip(pos, at):
        ax.annotate(text(lab, y), xy=(1.0, y0), xytext=(1.035, y1), xycoords="axes fraction", textcoords="axes fraction", va="center", fontsize=10.5, color=INK, annotation_clip=False,
                    arrowprops=dict(arrowstyle="-", color="#b5b5b5", lw=.8, shrinkA=1, shrinkB=5))


def head(fig, title, sub):
    fig.text(.075, .975, title, fontsize=16, fontweight="bold", va="top"); fig.text(.075, .945, sub, fontsize=11, color=MUTE, va="top")


def rule_chart(name, off, on, ticks, path):
    fig, ax = plt.subplots(3, 1, figsize=(9, 12), height_ratios=[1.35, 1.1, 1]); fig.subplots_adjust(.075, .06, .80, .855, hspace=.36)
    a, b = stats(off), stats(on)
    head(fig, f"{name}: without and with the daily sell rule", f"Without: {a['CAGR']:.1%} a year, worst fall {a['maxDD']:.0%}.   With: {b['CAGR']:.1%} a year, worst fall {b['maxDD']:.0%}.")
    S = lambda d: [("With the rule", on.loc[d:], ORANGE, 2), ("Without the rule (now)", off.loc[d:], BLUE, 2)]
    e1 = panel(ax[0], "$1 invested in January 2007", S("2007"), "log", ticks); e2 = panel(ax[1], "$1 invested in January 2023", S("2023"), "lin"); year_bars(ax[2], "Return each year (2026 to 21 December)", off, on)
    h, l = ax[0].get_legend_handles_labels(); fig.legend(h[::-1], l[::-1], loc="upper left", bbox_to_anchor=(.066, .925), ncol=2, frameon=False, fontsize=11, handlelength=1.6)
    fig.canvas.draw()
    for x, e in ((ax[0], e1), (ax[1], e2)):
        end_labels(x, e, lambda lab, y: f"{'Without' if lab.startswith('Without') else 'With'}  {usd(y.iloc[-1])}", .09)
    fig.text(.075, .018, "To 21 December 2026. Past prices replayed, after trading costs, before tax. With the rule: every switch made at the close.", fontsize=9.5, color=MUTE)
    fig.savefig(path, dpi=200, facecolor="white"); plt.close(fig)


def all_chart(S, path, title="The four portfolios and the S&P 500 since 2007", start="$1 invested in January 2007", ticks=(1, 3, 10, 30, 100, 300), notes=("To 21 December 2026. Past prices replayed, after trading costs, before tax. S&P 500 is SPY with dividends.",)):
    fig, ax = plt.subplots(2, 1, figsize=(9, 10), height_ratios=[2.5, 1]); fig.subplots_adjust(.145, .075, .74, .855, hspace=.3)
    head(fig, title, "As they stand today: only Conservative has the daily sell rule.")
    e = panel(ax[0], start, S, "log", list(ticks)); fall_bars(ax[1], "Worst fall from a high", [S[i] for i in (3, 4, 2, 1, 0)])
    h, l = ax[0].get_legend_handles_labels(); o = [l.index(x) for x in ("Very Aggressive", "Aggressive", "Moderate", "Conservative", "S&P 500")]
    fig.legend([h[i] for i in o], [l[i] for i in o], loc="upper left", bbox_to_anchor=(.066, .93), ncol=5, frameon=False, fontsize=10.5, handlelength=1.4, columnspacing=1.3)
    fig.canvas.draw(); end_labels(ax[0], e, lambda lab, y: f"{lab}  {usd(y.iloc[-1])}", .055)
    fig.text(.075, .012, "\n".join(notes), fontsize=9.5, color=MUTE, linespacing=1.5)
    fig.savefig(path, dpi=200, facecolor="white"); plt.close(fig)


def mod_chart(path):
    """Entry 139: Moderate now, with half its TLT in TMF, and with the sell rule, in both eras. Drawn on matrix v15; v16 adopted the bond change."""
    from research.mod_max import go, setup
    era = setup(); opt = [("With the sell rule", ("P",), ORANGE), ("With the bond change", ("S1",), AQUA), ("Now", (), BLUE)]
    fig, ax = plt.subplots(3, 1, figsize=(9, 11.5), height_ratios=[1.2, 1.2, .75]); fig.subplots_adjust(.075, .075, .74, .865, hspace=.38)
    head(fig, "Moderate: what each change would have done", "The bond change adds a little in both periods. The sell rule helped before 2007 and cost since.")
    R = {n: [(l, go(e, k).loc[:"2006" if n == "1987-2006" else None], c, 2) for l, k, c in opt] for n, e in era.items()}
    ends = [panel(ax[0], "$1 invested in January 1987, to the end of 2006", R["1987-2006"], "log", [1, 2, 5, 10]), panel(ax[1], "$1 invested in January 2007, to 21 December 2026", R["2007-2026"], "log", [1, 2, 5, 10])]
    bare(ax[2], "Worst fall from a high", "y"); ax[2].grid(False); ax[2].set_yticks([]); ax[2].spines["bottom"].set_visible(False); ax[2].set_ylim(-32, 0); ax[2].xaxis.tick_top()
    for g, n in enumerate(R):
        for i, (l, q, c, _) in enumerate(R[n][::-1]):
            v = stats(q)["maxDD"] * 100; x = g + (i - 1) * .2; ax[2].bar(x, v, .17, color=c); ax[2].text(x, v - 1.2, f"{v:.0f}%", ha="center", va="top", fontsize=11)
    ax[2].set_xticks([0, 1], ["1987 to 2006", "2007 to 2026"], color=INK); ax[2].tick_params(length=0)
    h, l = ax[0].get_legend_handles_labels(); fig.legend(h[::-1], l[::-1], loc="upper left", bbox_to_anchor=(.066, .93), ncol=3, frameon=False, fontsize=11, handlelength=1.6)
    fig.canvas.draw()
    for a, e in zip(ax, ends): end_labels(a, e, lambda lab, y: f"{lab}  ${y.iloc[-1]:.2f}", .08)
    fig.text(.075, .02, "Past prices replayed, after trading costs, before tax. Sell rule: every switch made at the close.", fontsize=9.5, color=MUTE); fig.savefig(path, dpi=200, facecolor="white"); plt.close(fig)


def old_chart(path):
    """The four portfolios on the older engine, 1987 to 2006."""
    from research.mod_max import go, setup
    e = setup()["1987-2006"]; T = {t: go(e, ("P",) if t == "CONS" else (), tier=t).loc[:"2006"] for t in ("CONS", "MOD", "AGG", "VAGG")}
    T["SPX"] = e["rets"]["VFINX"].loc[T["MOD"].index[0]:"2006"]
    print(T["MOD"].index[0].date(), T["MOD"].index[-1].date(), "missing S&P days", int(T["SPX"].isna().sum()))
    y = {t: ((1 + r).groupby(r.index.year).prod() - 1) * 100 for t, r in T.items()}
    for t, r in T.items(): s = stats(r); print(f"{t:5s} {s['CAGR']:+.1%} / {s['maxDD']:.1%}  $1 = {(1 + r).prod():.2f}  " + " ".join(f"{k % 100:02d}:{v:.0f}" for k, v in y[t].items()))
    all_chart([("S&P 500", T["SPX"], "#8a8a8a", 1.5), ("Conservative", T["CONS"], AQUA, 2), ("Moderate", T["MOD"], YELLOW, 2), ("Very Aggressive", T["VAGG"], RED, 2), ("Aggressive", T["AGG"], BLUE, 2)], path,
              "The four portfolios and the S&P 500, 1987 to 2006", "$1 invested in early 1987", (1, 3, 10, 30, 100),
              ("Past prices replayed, after trading costs, before tax. Most of these ETFs did not exist yet, so index and mutual fund", "prices stand in, and the 2x and 3x funds are calculated from them. S&P 500 is an index fund with dividends."))


def half_chart(path):
    """Entry 143: AGG now, with half sold below the 200-day average, and with the full sell rule."""
    from research.fast_crash import FALLS, fall, load, sim
    e = load(); m = "2007-2026"; opt = [("Full rule", "G", ORANGE), ("Sell half", "A", AQUA), ("Now", "", BLUE)]
    R = {k: {n: sim(e[n], k) for n in e} for _, k, _ in opt}
    fig, ax = plt.subplots(3, 1, figsize=(9, 12), height_ratios=[1.3, 1.1, 1]); fig.subplots_adjust(.075, .06, .80, .855, hspace=.36)
    head(fig, "Aggressive: selling half when the S&P 500 is below its line", "Since 2007. " + "   ".join(f"{l}: {stats(R[k][m])['CAGR']:.1%} a year, worst fall {stats(R[k][m])['maxDD']:.0%}." for l, k, _ in opt[::-1][:2]))
    S = lambda d: [(l, R[k][m].loc[d:], c, 2) for l, k, c in opt]
    ends = [panel(ax[0], "$1 invested in January 2007", S("2007"), "log", [1, 3, 10, 30, 100]), panel(ax[1], "$1 invested in January 2023", S("2023"), "lin")]
    bare(ax[2], "Aggressive in four fast falls of the S&P 500", "y"); ax[2].grid(False); ax[2].set_yticks([]); ax[2].spines["bottom"].set_visible(False); ax[2].set_ylim(-50, 0); ax[2].xaxis.tick_top()
    for g, (a, b) in enumerate(FALLS):
        for i, (l, k, c) in enumerate(opt[::-1]):
            v = fall(R[k]["1987-2006" if a < "2007" else m], a, b) * 100; x = g + (i - 1) * .25; ax[2].bar(x, v, .22, color=c); ax[2].text(x, v - 1.5, f"{v:.0f}%", ha="center", va="top", fontsize=10.5)
    ax[2].set_xticks(range(4), ["1987", "1998", "Late 2018", "2020"], color=INK); ax[2].tick_params(length=0)
    h, l = ax[0].get_legend_handles_labels(); fig.legend(h[::-1], l[::-1], loc="upper left", bbox_to_anchor=(.066, .925), ncol=3, frameon=False, fontsize=11, handlelength=1.6)
    fig.canvas.draw()
    for a, q in zip(ax, ends): end_labels(a, q, lambda lab, y: f"{lab}  {usd(y.iloc[-1])}", .09)
    fig.text(.075, .018, "To 21 December 2026. Past prices replayed, after trading costs, before tax. Every switch made at the close.", fontsize=9.5, color=MUTE); fig.savefig(path, dpi=200, facecolor="white"); plt.close(fig)
    for lab, k, _ in opt: print(lab, " ".join(f"since {d} {(1 + R[k][m].loc[d:]).prod():.2f}" for d in ("2007", "2023")), "years", {y: round(v * 100) for y, v in ((1 + R[k][m]).groupby(R[k][m].index.year).prod() - 1).items()})


if __name__ == "__main__":
    import sys
    if "--half" in sys.argv: OUT.mkdir(parents=True, exist_ok=True); half_chart(OUT / "aggressive_sell_half.png"); sys.exit()
    if "--old" in sys.argv: OUT.mkdir(parents=True, exist_ok=True); old_chart(OUT / "four_portfolios_1987_2006_v16.png"); sys.exit()
    if "--mod" in sys.argv: OUT.mkdir(parents=True, exist_ok=True); mod_chart(OUT / "moderate_options.png"); sys.exit()
    off, on, spy = data(); OUT.mkdir(parents=True, exist_ok=True)
    for n, r in [*((f"{t} without", r) for t, r in off.items()), *((f"{t} with", r) for t, r in on.items()), ("S&P 500", spy)]:
        s = stats(r); print(f"{n:14s} {s['CAGR']:+.1%} / {s['maxDD']:.1%}  $1 = {(1 + r).prod():.2f}, since 2023 {(1 + r.loc['2023':]).prod():.2f}")
    y = lambda r: ((1 + r).groupby(r.index.year).prod() - 1) * 100
    T = {"AGG off": off["AGG"], "AGG on": on["AGG"], "VAGG off": off["VAGG"], "VAGG on": on["VAGG"], "MOD": off["MOD"], "CONS": on["CONS"], "SPY": spy}
    import pandas as pd
    print(pd.DataFrame({k: y(r) for k, r in T.items()}).round(0).astype(int).to_string())
    rule_chart("Aggressive", off["AGG"], on["AGG"], [1, 3, 10, 30, 100], OUT / "aggressive_sell_rule.png")
    rule_chart("Very Aggressive", off["VAGG"], on["VAGG"], [1, 3, 10, 30, 100, 300], OUT / "very_aggressive_sell_rule.png")
    all_chart([("S&P 500", spy, "#8a8a8a", 1.5), ("Conservative", on["CONS"], AQUA, 2), ("Moderate", off["MOD"], YELLOW, 2), ("Very Aggressive", off["VAGG"], RED, 2), ("Aggressive", off["AGG"], BLUE, 2)], OUT / "four_portfolios_v16.png")
