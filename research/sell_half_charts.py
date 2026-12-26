"""Entry 143 charts: AGG now and with half sold below the 200-day average, in every year the S&P 500 fell 15% or more, and from 2001.

    python3 -m research.sell_half_charts [saved series]
"""
import sys

import pandas as pd
from research.fast_crash import load, sim
from research.portfolio_charts import AQUA, BLUE, INK, MUTE, OUT, FuncFormatter, bare, end_labels, head, md, panel, plt, usd
from research.sell_triggers import stats

GREY = "#9a9a9a"


def series():
    """Daily returns: 1987-2006 engine to the end of 2006, then the modern engine."""
    e = load(); cut = lambda a, b: pd.concat([a.loc[:"2006"], b.loc["2007":]]); o, m = e["1987-2006"], e["2007-2026"]
    d = pd.DataFrame({"now": cut(sim(o), sim(m)), "half": cut(sim(o, "A"), sim(m, "A"))}); d["spx"] = cut(o["rets"]["VFINX"], m["rets"]["SPY"]).reindex(d.index).fillna(0.0)
    assert d.index.is_unique and d.index.is_monotonic_increasing and d.notna().all().all(); return d


def path(r):
    """Growth in percent, starting from 0 on the last day before."""
    y = (1 + r).cumprod(); return (pd.concat([pd.Series([1.0], index=[r.index[0] - pd.Timedelta(days=1)]), y]) - 1) * 100


def fell(r):
    y = path(r) / 100 + 1; return (y / y.cummax() - 1).min()


def years(d, out):
    Y = [y for y, g in d.groupby(d.index.year) if fell(g.spx) <= -.15 or y == 2026]; n = -(-len(Y) // 3)
    fig, ax = plt.subplots(n, 3, figsize=(10, 3.0 * n + 1.9)); fig.subplots_adjust(.07, .055, .975, 1 - 1.95 / (3.0 * n + 1.9), hspace=.62, wspace=.26)
    fig.text(.07, .982, "Aggressive in big sell-off years, with and without selling half", fontsize=17, fontweight="bold", va="top")
    fig.text(.07, .962, "Every year since 1987 when the S&P 500 fell 15% or more from a high, plus 2026. Change since the start of the year.", fontsize=11, color=MUTE, va="top")
    for a, y in zip(ax.flat, Y):
        g = d[d.index.year == y]
        for k, c, w, l in (("spx", GREY, 1.4, "S&P 500"), ("now", BLUE, 2.2, "Aggressive now"), ("half", AQUA, 1.5, "With sell half")): p = path(g[k]); a.plot(p.index, p, color=c, lw=w, label=l)
        bare(a, str(y), "y"); a.title.set_position((0, 1)); a.set_title(str(y), loc="left", fontsize=13, fontweight="semibold", pad=24); a.axhline(0, color=GREY, lw=.8, zorder=1)
        t = lambda k: f"{path(g[k]).iloc[-1]:+.0f}%".replace("-0%", "0%").replace("+0%", "0%"); a.text(0, 1.055, f"Now {t('now')}   Sell half {t('half')}   S&P {t('spx')}", transform=a.transAxes, fontsize=9.8, color=INK)
        a.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%")); a.yaxis.set_major_locator(plt.MaxNLocator(5)); a.set_xlim(pd.Timestamp(y, 1, 1), pd.Timestamp(y, 12, 31))
        a.set_xticks([pd.Timestamp(y, m, 1) for m in (1, 4, 7, 10)]); a.xaxis.set_major_formatter(md.DateFormatter("%b")); a.tick_params(labelsize=9.5)
    for a in list(ax.flat)[len(Y):]: a.axis("off")
    h, l = ax[0, 0].get_legend_handles_labels(); fig.legend(h[1:] + h[:1], l[1:] + l[:1], loc="upper left", bbox_to_anchor=(.062, .951), ncol=3, frameon=False, fontsize=11, handlelength=1.6)
    fig.text(.07, .012, "Scales differ. Where only green shows, the two are the same. 1987 starts in February.\nIndex and fund stand-ins before 2007. After trading costs, before tax.", fontsize=9.3, color=MUTE); fig.savefig(out, dpi=200, facecolor="white"); plt.close(fig)
    for y in Y: g = d[d.index.year == y]; print(y, " ".join(f"{k} {path(g[k]).iloc[-1]:+.1f}% fall {fell(g[k]):.1%}" for k in d), "days different", int((g.now - g.half).abs().gt(1e-9).sum()))


def since(d, start, out):
    d = d.loc[start:]; s = {k: stats(d[k]) for k in d}
    fig, ax = plt.subplots(2, 1, figsize=(9, 10), height_ratios=[1.7, 1]); fig.subplots_adjust(.085, .075, .79, .83, hspace=.32)
    head(fig, f"Aggressive since {start}, with and without selling half", "   ".join(f"{l}: {s[k]['CAGR']:.1%} a year, worst fall {s[k]['maxDD']:.0%}." for l, k in (("Now", "now"), ("Sell half", "half"))))
    S = [("S&P 500", d.spx, GREY, 1.6), ("Now", d.now, BLUE, 2.2), ("Sell half", d.half, AQUA, 1.6)]; ends = panel(ax[0], f"$1 invested in January {start}", S, "log", [1, 3, 10, 30, 100, 300])
    y = lambda k: ((1 + d[k]).groupby(d.index.year).prod() - 1) * 100; q = y("half") - y("now"); bare(ax[1], "Sell half against now, percentage points each year", "y"); ax[1].bar(q.index, q, .7, color=AQUA); ax[1].axhline(0, color=GREY, lw=1); ax[1].spines["bottom"].set_visible(False)
    for i, v in q.items():
        if abs(v) >= .5: ax[1].text(i, v + (.6 if v > 0 else -.6), f"{v:+.0f}", ha="center", va="bottom" if v > 0 else "top", fontsize=9.5)
    ax[1].set_ylim(q.min() - 3, q.max() + 3); ax[1].set_xticks(range(int(start), 2027, 3)); ax[1].set_xlim(int(start) - .6, 2026.6)
    h, l = ax[0].get_legend_handles_labels(); fig.legend([h[1], h[2], h[0]], [l[1], l[2], l[0]], loc="upper left", bbox_to_anchor=(.076, .915), ncol=3, frameon=False, fontsize=11, handlelength=1.6)
    fig.canvas.draw(); end_labels(ax[0], ends, lambda lab, v: f"{lab}  {usd(v.iloc[-1])}", .06)
    fig.text(.085, .02, "To 21 December 2026. Each step up the top scale is about 3 times the last. Index and fund stand-ins before 2007.\nPast prices replayed, after trading costs, before tax. Every switch made at the close.", fontsize=9.3, color=MUTE); fig.savefig(out, dpi=200, facecolor="white"); plt.close(fig)
    print(f"since {start}", {k: (round(v["CAGR"] * 100, 1), round(v["maxDD"] * 100, 1), round(float((1 + d[k]).prod()), 1)) for k, v in s.items()}); print(q.round(1).to_dict())


if __name__ == "__main__":
    d = pd.read_pickle(sys.argv[1]) if len(sys.argv) > 1 else series()
    years(d, OUT / "aggressive_sell_half_selloff_years.png"); since(d, "2001", OUT / "aggressive_sell_half_since_2001.png")
