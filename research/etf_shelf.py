"""Entry 150: equal-weight, factor, dividend and risk-parity ETFs against SPY and QQQ, by regime (descriptive).

    python3 -m research.etf_shelf
"""
import pandas as pd, numpy as np
from concurrent.futures import ThreadPoolExecutor
from research.swing.data import fetch_ohlc
from research import half_guard as h
T="SPY QQQ RSP QQQE USMV SPLV MTUM SPMO QUAL SPHQ VLUE COWZ SCHD IWM RPAR".split()
def g(t):
    try: return t,fetch_ohlc(t,"2000-01-01")
    except Exception as e: return t,str(e)[:90]
with ThreadPoolExecutor(4) as p: R=dict(p.map(g,T))
d=pd.DataFrame({t:(x["adjclose"] if "adjclose" in x else x["close"]) for t,x in R.items() if not isinstance(x,str)})
print("failed",{t:x for t,x in R.items() if isinstance(x,str)})
E=h.load(); act=E["AGG","2007-2026"]["act"]; reg=pd.Series({s+pd.offsets.MonthEnd(1):a[0] for s,a in act.items()}); reg.index=reg.index.to_period("M")
def st(s):
    y=(s.index[-1]-s.index[0]).days/365.25; r=s.pct_change().dropna(); return f"{((s.iloc[-1]/s.iloc[0])**(1/y)-1)*100:5.1f}% / {(s/s.cummax()-1).min()*100:4.0f}% / {r.mean()/r.std()*252**.5:.2f}"
m=d.resample("ME").last().pct_change(fill_method=None); m.index=m.index.to_period("M")
for t in d:
    s=d[t].dropna(); s=s[s.index>="2007-01-01"]; b=d.loc[s.index]
    q=reg.reindex(m.index); ok=m[t].notna()&q.notna()&(m.index>=str(s.index[1].to_period("M")+1))
    an=lambda k,c:(lambda z:((1+z).prod()**(12/len(z))-1)*100)(m.loc[ok&(q==k),c])
    print(f"{t:5s} {s.index[0].date()} {st(s)} | SPY {st(b.SPY.dropna())} | QQQ {st(b.QQQ.dropna())} | in-regime fund/SPY/QQQ "+"  ".join(f"{k}(n{int((ok&(q==k)).sum())}) {an(k,t):.0f}/{an(k,'SPY'):.0f}/{an(k,'QQQ'):.0f}" for k in "GRSD"))
f=[("2007-10-09","2009-03-09"),("2020-02-19","2020-03-23"),("2022-01-03","2022-10-12"),("2026-10-06","2026-12-23")]
print("\nfalls",f)
for t in d: print(t,[f"{d[t].dropna().asof(b)/d[t].dropna().asof(a)-1:+.0%}" if d[t].first_valid_index()<=pd.Timestamp(a) else "n/a" for a,b in f])
