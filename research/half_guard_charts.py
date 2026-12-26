"""Entry 145: chart of half the daily guard on VAGG, MOD and CONS, and VAGG on nearby settings (chosen after the results).

    python3 -m research.half_guard returns.pkl && python3 -m research.half_guard_charts returns.pkl
"""
import sys
from multiprocessing import get_context

import numpy as np, pandas as pd
from research import half_guard as h
from research.fast_crash import FALLS, fall, sim, yr
from research.portfolio_charts import AQUA, BLUE, INK, MUTE, OUT, bare, plt

N = ("1987-2006", "2007-2026"); ROWS = (("VAGG", "Very Aggressive", "none", "Now (no sell rule)"), ("MOD", "Moderate", "none", "Now (no sell rule)"), ("CONS", "Conservative", "full", "Now (sells everything)"))


def near(a): n, par = a; return sim(h.ERA["VAGG", n], "A", **par)


def chart(R, out):
    fig, ax = plt.subplots(3, 2, figsize=(10, 12.5), width_ratios=[1, 1.35]); fig.subplots_adjust(.05, .06, .98, .83, hspace=.62, wspace=.16)
    fig.text(.05, .975, "Selling half below the S&P 500's 200-day average, on the other three", fontsize=16.5, fontweight="bold", va="top")
    fig.text(.05, .945, "Left: four fast falls of the S&P 500. Right: points gained or lost each year against what each one does now.", fontsize=11, color=MUTE, va="top")
    for (t, name, cur, lab), (a, b) in zip(ROWS, ax):
        g = lambda o: [fall(R[t, N[x[0] >= "2007"], o, 0], *x) * 100 for x in FALLS]; bare(a, name, "y"); a.grid(False); a.set_yticks([]); a.spines["bottom"].set_visible(False); a.xaxis.tick_top(); lo = min(g(cur) + g("half"))
        for o, c, d in ((cur, BLUE, -.2), ("half", AQUA, .2)):
            for i, v in enumerate(g(o)): a.bar(i + d, v, .36, color=c); a.text(i + d, v + lo * .03, f"{v:.0f}%", ha="center", va="top", fontsize=10)
        a.set_xticks(range(4), ["1987", "1998", "Late 2018", "2020"], color=INK); a.set_ylim(lo * 1.15, 0); a.set_title(name, loc="left", fontsize=13, fontweight="semibold", pad=14)
        y = lambda o: pd.concat([yr(R[t, N[0], o, 0]).loc[2001:2006], yr(R[t, N[1], o, 0])]) * 100; q = y("half") - y(cur); bare(b, "Sell half against now, points a year", "y"); b.title.set_fontsize(11); b.bar(q.index, q, .7, color=AQUA); b.axhline(0, color="#9a9a9a", lw=1); b.spines["bottom"].set_visible(False)
        pad = (q.max() - q.min()) * .02
        for i, v in q.items():
            if abs(v) >= .5: b.text(i, v + (pad if v > 0 else -pad), f"{v:+.1f}" if q.abs().max() < 3 else f"{v:+.0f}", ha="center", va="bottom" if v > 0 else "top", fontsize=9)
        b.set_ylim(q.min() - 6 * pad, q.max() + 6 * pad); b.set_xticks(range(2002, 2027, 4))
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in (BLUE, AQUA)], ["Now (Conservative already sells everything)", "Sell half"], loc="upper left", bbox_to_anchor=(.042, .928), ncol=2, frameon=False, fontsize=11, handlelength=1.1)
    fig.text(.05, .018, "Scales differ. To 21 December 2026. Past prices replayed, after trading costs, before tax. Index and fund stand-ins before 2007.", fontsize=9.3, color=MUTE); fig.savefig(out, dpi=200, facecolor="white"); plt.close(fig)


if __name__ == "__main__":
    R = pd.read_pickle(sys.argv[1]); chart(R, OUT / "sell_half_other_portfolios.png"); h.ERA = h.load(); B = {n: R["VAGG", n, "none", 0] for n in N}
    P = [{"ma": m} for m in (150, 180, 220, 250)] + [{"half": x} for x in (.25, .75)]
    with get_context("fork").Pool(4) as p: r = p.map(near, [(n, x) for x in P for n in N], chunksize=1)
    for i, x in enumerate(P):
        s, f, gap, lim, mk = h.marks(dict(zip(N, r[2 * i:2 * i + 2])), B, "VAGG"); print("VAGG", x, "  ".join(f"{s[n]['CAGR']:+.1%} / {s[n]['maxDD']:.0%}" for n in N), "falls", " ".join(f"{a:+.0%}" for a, _ in f), f"worst year {gap.min() * 100:+.0f} ({gap.idxmin()})", "marks", "".join("Y" if k else "-" for k in mk))
