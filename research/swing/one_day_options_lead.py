"""Entry 126, added after the results: stress on the one lead (run study_1dte first)."""

import pandas as pd, numpy as np
from research.swing.study_1dte import *
T=pd.read_pickle(CACHE/"options_eod"/"trades_126.pkl"); R=pd.read_csv(ROOT/"research/swing/one_day_options_results.csv")
print("Holm p of the lead:", R[(R.h=="H2")&(R.setup=="S2")&(R.struct=="O1")].holm.values, "| trials with positive mean", (R["mean"]>0).sum(), "of 32; H1", (R[R.h=="H1"]["mean"]>0).sum())
x=T[(T.h=="H2")&(T.o=="O1")&T.S2]; d=x.groupby("date").agg(ret=("ret","mean"),etf3=("etf3","mean"),n=("ret","size"),cost=("cost","mean"))
print("dates",len(d),"median",f"{d.ret.median():+.0%}","lost 90%+",f"{(d.ret<-.9).mean():.0%}","mean cost per contract $",round(100*x.cost.mean()),"median hold",x.hold.median())
s=d.ret.sort_values(ascending=False); print("best five",{k.date().isoformat():f"{v:+.0%}" for k,v in s.head(5).items()}); 
for k in (1,3,5): y=s.iloc[k:]; print(f"without best {k}: mean {y.mean():+.0%} t {y.mean()/(y.std()/len(y)**.5):+.2f}")
print("3x ETF same dates: mean",f"{d.etf3.mean():+.2%}",f"win {(d.etf3>0).mean():.0%} worst {d.etf3.min():+.0%} t {d.etf3.mean()/(d.etf3.std()/len(d)**.5):.2f}","halves",d.etf3.loc[:"2016"].mean().round(4),d.etf3.loc["2017":].mean().round(4))
print("by year", d.groupby(d.index.year).ret.agg(["size","mean"]).round(2).T.to_string())
run=(d.ret<0).astype(int); print("longest losing run", run.groupby((run==0).cumsum()).sum().max())
for sh in (.05,.10,.25): print(sh,[round(v,2) for v in money(x,"ret",share=sh,whole=False)])
h=T[(T.h=="H1")&(T.o=="O1")]
print("H1 S2 dates 28 mean etf3", h[h.S2].etf3.mean())
