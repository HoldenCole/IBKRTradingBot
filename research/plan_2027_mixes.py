"""Twelve-month ranges of the portfolios and mixes of them, all starts and starts near the S&P 500's 200-day average. Descriptive.

    python3 -m research.plan_2027_mixes <weights file from research.after_tax_days> <file to save>
"""
import sys
import numpy as np, pandas as pd
from research import timing as t
from research.after_tax_days import KS,N,T
from research.swing.data import fetch_ohlc
D=pd.read_pickle(sys.argv[1]); g=fetch_ohlc("^GSPC","1985-01-01")["raw_close"].dropna(); gap=(g/g.rolling(200).mean()-1); A=252
MIX={"AGG":{"AGG":1},"75 AGG 25 VAGG":{"AGG":.75,"VAGG":.25},"75 AGG 25 MOD":{"AGG":.75,"MOD":.25},"50 AGG 50 MOD":{"AGG":.5,"MOD":.5},"50 AGG 50 CONS":{"AGG":.5,"CONS":.5},"MOD":{"MOD":1},"CONS":{"CONS":1},"VAGG":{"VAGG":1},"SPX":None}
rows=[]; ten={}
for n in N:
    R=D["R"][n]; end=pd.Timestamp("2006-12-31") if n==N[0] else R.index[-1]; r={p:{k:t.ret(D["W"][n,k][p].fillna(0.),R).loc[D["first"][n]:end] for k in KS} for p in T}; s=R["VFINX" if n==N[0] else "SPY"].loc[D["first"][n]:end]
    for m,w in MIX.items():
        for k in (KS if w else (0,)):
            x=[(r[p][k],v) for p,v in w.items()] if w else [(s,1)]; E=[((1+a).cumprod(),v) for a,v in x]; idx=E[0][0].index
            for i in range(1,len(idx)-A):
                if idx[i].month==idx[i-1].month: continue
                path=sum(v*e.iloc[i-1:i+A].values/e.iloc[i-1] for e,v in E); rows.append((n,m,k,idx[i],path[-1]-1,(path/np.maximum.accumulate(path)-1).min(),path.min()-1,gap.asof(idx[i-1])))
            if len(E)==1:
                e=E[0][0]; c=(e.iloc[2520:].values/e.iloc[:-2520].values)**.1-1; ten.setdefault(m,[]).append(c.min())
X=pd.DataFrame(rows,columns="era mix k start ret low under gap".split()); X.to_pickle(sys.argv[2])
def show(x,l):
    print("\n"+l); 
    for m in MIX:
        v=x[x.mix==m]; print(f"{m:15s} n={v.start.nunique()} 5% {v.ret.quantile(.05):+.0%} 25% {v.ret.quantile(.25):+.0%} mid {v.ret.median():+.0%} 75% {v.ret.quantile(.75):+.0%} 95% {v.ret.quantile(.95):+.0%} | lose {(v.ret<0).mean():.0%} | lose 20%+ from start at some point {(v.under<=-.2).mean():.0%} | fall mid {v.low.median():.0%} 1in10 {v.low.quantile(.1):.0%} 1in20 {v.low.quantile(.05):.0%} worst {v.low.min():.0%}")
show(X,"all"); show(X[X.gap.abs()<.03],"S&P within 3% of its 200-day at the start")
print("\nworst ten-year stretch, average of days by era",{m:[f"{np.mean(v[:8] if len(v)>2 else v[:1]):+.1%}",f"{np.mean(v[8:] if len(v)>2 else v[1:]):+.1%}"] for m,v in ten.items()})
