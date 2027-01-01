"""Data for the Quadrant Annual (src/report/annual.py), 2026 edition. Descriptive; nothing here trades.

Run each part into the same folder, then build the report. Parts are independent, so they can run side by side:

    python3 -m research.annual_2026 prices  <folder>     # two years of adjusted closes, 76 markets    -> mkt26.pkl
    python3 -m research.annual_2026 replay  <folder>     # today's rules replayed to 31 December 2026  -> m26.pkl
    python3 -m research.annual_2026 signals <folder>     # quadrant balances, as in the weekly report  -> report_data_2026-12-31.pkl
    python3 -m research.annual_2026 stress  <folder>     # January's list through past years (after replay) -> cr27.pkl, sw27.pkl
    python3 -m research.plan_after_tax run <days file> <folder>/plantax.pkl      # see that file
    python3 -m src.report.annual <folder>

The price source had not recorded DBC's $0.86433 payout (ex-date 21 December 2026), so replay() adds it once by hand.
"""
import pathlib
import pickle
import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd


def prices(S):
    from src.data.yahoo import fetch_yahoo_daily as f
    T="^GSPC ^NDX SPY QQQ RSP IWM EFA EEM SMH SOXL IGV TLT IEF SHY HYG LQD GLD SLV GDX DBC USO BNO CPER UNG XLK XLC XLY XLF XLI XLB XLE XLV XLP XLU XLRE QLD TQQQ TMF SCO ERX ERY DBMF KMLM BTC-USD ^TNX ^TYX ^FVX ^IRX ^VIX DX-Y.NYB CL=F BZ=F NG=F GC=F NVDA MSFT AAPL GOOGL AMZN META AVGO TSLA ORCL AMD MU INTC PLTR BIL VTV VUG MTUM BRK-B JPM XOM LLY WMT".split()
    def g(t):
        try: return t,f(t,"2y")
        except Exception as e: return t,None
    with ThreadPoolExecutor(6) as p: X=dict(p.map(g,T))
    print("missing", [t for t in X if X[t] is None]); pickle.dump(X, open(S / "mkt26.pkl", "wb"))


def engine(S):
    """The research engine with its own price folder and prices to the end of 2026 (its END date is exclusive)."""
    import research.engine as E
    E.END = "2027-01-01"; E.CACHE = S / "cache27b"; E.CACHE.mkdir(exist_ok=True); return E


def replay(S):
    E = engine(S); C = E.CACHE
    with ThreadPoolExecutor(5) as p: list(p.map(E.price, sorted(set(E.CORE)|set(E.BREADTH))))
    f0=C/'DBC.csv'; d=pd.read_csv(f0,index_col=0,parse_dates=True); ex=pd.Timestamp('2026-12-21')
    if not (C/'fixed').exists():
        b=d.index<ex; d.loc[b]*=1-.86433/float(d[b].iloc[-1,0]); d.to_csv(f0); (C/'fixed').touch()
    from research import half_guard as h, steps
    from research.fast_crash import sim
    from src.portfolio.daily_guard import GUARDED
    from src.portfolio.matrix import STEPPED
    h.ERA=h.load(); n=steps.N[1]; steps.prepare(h.ERA,(n,))
    px=E.load_all(); print(px.index[-1], px.DBC.tail(3).to_dict())
    R={t: steps.run((t,n,"P1",0))[1] if t in STEPPED else sim(h.ERA[t,n],"A",half=s) for t,s in GUARDED.items()}
    R=pd.DataFrame(R); R["HALF"]=.5*R.AGG+.5*R.MOD; R["SPY"]=px.SPY.pct_change().reindex(R.index)
    Z=steps.Z[n]; g,i=Z['growth']['P1'],Z['infl']['P1']; one=pd.DataFrame({'g':Z['growth']['now'],'i':Z['infl']['now']})
    pickle.dump(dict(R=R,g=g,i=i,one=one,px=px,F=Z['F']),open(S/'m26.pkl','wb'))


def signals(S):
    from src.report import data as D
    pickle.dump(D.gather(), open(S / "report_data_2026-12-31.pkl", "wb"))


def stress(S):
    engine(S); from research import crash_replay as cr, stress_2027 as s
    PE = s.PEAKS
    cr.CRASH={k:(a,str((pd.Timestamp(a)+pd.Timedelta(days=372)).date())) for k,a in PE.items()}; s.run([(k,l,u) for u in (0,1) for k in PE for l in cr.LAGS],str(S/'cr27.pkl'))
    M=pd.date_range("1987-01-31","2025-11-30",freq="3ME"); cr.CRASH={str(m.date())[:7]:(str((m-pd.offsets.BDay(0) if m.dayofweek<5 else m-pd.offsets.BDay(1)).date()),str((m+pd.Timedelta(days=372)).date())) for m in M}; s.run([(k,0,u) for u in (0,1) for k in cr.CRASH],str(S/'sw27.pkl'))
    s.report(str(S/'cr27.pkl'),str(S/'sw27.pkl'))


if __name__ == "__main__":
    {"prices": prices, "replay": replay, "signals": signals, "stress": stress}[sys.argv[1]](pathlib.Path(sys.argv[2]))
