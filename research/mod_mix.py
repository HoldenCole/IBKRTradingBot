"""Entry 139 follow-up, chosen after seeing mod_max: AGG and CONS mixed in other shares, against MOD with half its TLT in TMF (S1).

    python3 -m research.mod_mix
"""
from research.mod_max import go, halves, pd, run, setup, stats
from research.sell_triggers import COST


def blend(e, a, lag=0, guard=True):
    """One account holding a*AGG + (1-a)*CONS as target weights, reset daily; costs on every book change, CONS part guarded."""
    A, C = e["act"]["AGG"], e["act"]["CONS"]; S = {k: e["alt"][k] for k in e["alt"]}; mix = lambda x, y: {k: a * x.get(k, 0) + (1 - a) * y.get(k, 0) for k in set(x) | set(y)}
    act = {s: (A[s][0], mix(A[s][1], C[s][1])) for s in A}; alt = {k: {s: (v["AGG"][s][0], mix(A[s][1], v["CONS"][s][1])) for s in A} for k, v in S.items()}
    return run(e["rets"], act, alt, e["in"] if guard else None, "DEF" if guard else None, lag, COST)[0]


if __name__ == "__main__":
    era = setup(); base = {n: go(e) for n, e in era.items()}; s1 = {n: go(e, ("S1",)) for n, e in era.items()}

    def show(lab, R):
        st = [stats(r) for r in R.values()]; y = (1 + R["2007-2026"].loc["2026"]).prod() - 1
        print(f"{lab:36s}" + "".join(f"{x['CAGR']:+6.1%} / {x['maxDD']:6.1%} / {x['Sortino']:4.2f}   " for x in st) + f"{y:+5.0%}   " + " ".join(f"{x:+6.1%}" for x in sum((halves(r) for r in R.values()), [])))
    print(f"{'':36s}{'1987-2006':27s}{'2007-2026':27s}{'2026':>5s}   CAGR by half"); show("MOD now", base); show("MOD with S1", s1)
    for a in (.25, .3, .35, .4, .5):
        show(f"AGG {a:.0%}, CONS {1 - a:.0%}", {n: blend(e, a) for n, e in era.items()})
    for a in (.35, .4):
        show(f"AGG {a:.0%}, one session late", {n: blend(e, a, 1) for n, e in era.items()}); show(f"AGG {a:.0%}, no guard", {n: blend(e, a, guard=False) for n, e in era.items()})
    y = lambda r: ((1 + r).groupby(r.index.year).prod() - 1) * 100
    for n, e in era.items():
        print(pd.DataFrame({"MOD": y(base[n]), "S1": y(s1[n]), "35/65": y(blend(e, .35)), "35/65 none": y(blend(e, .35, guard=False))}).round(0).astype(int).T.to_string())
