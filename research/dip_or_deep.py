"""Entry 140 (descriptive). Argument: a folder holding FRED CSVs BAA GS10 ICSA UNRATE TB3MS BAA10Y (fredgraph.csv?id=SERIES). Data as revised."""
import sys; sys.path.insert(0, __file__.rsplit("/research/", 1)[0])
import pandas as pd, numpy as np
from src.data.yahoo import fetch_yahoo_daily
from research.swing.data import fetch_ohlc
c=fetch_ohlc("^GSPC","1955-01-01")["close"].dropna()
F={s:pd.read_csv(f"{sys.argv[1]}/{s}.csv",index_col=0,parse_dates=True,na_values=".").iloc[:,0].dropna() for s in ("BAA","GS10","ICSA","UNRATE","TB3MS","BAA10Y")}
spr=(F["BAA"]-F["GS10"]).dropna(); 
pub=lambda s,d,lag: s[s.index<=d-pd.Timedelta(days=lag)]
rows=[]; hi=c.iloc[0]; hd=c.index[0]; st=None
for d,p in c.items():
    if st is None:
        if p>=hi: hi,hd=p,d
        elif p<=hi*.9: st=d
    if st is not None and p>=hi: seg=c[hd:d]; rows.append((hd,st,seg.min()/hi-1,seg.idxmin(),d)); hi,hd,st=p,d,None
if st is not None: seg=c[hd:]; rows.append((hd,st,seg.min()/hi-1,seg.idxmin(),None))
out=[]
for hd,st,dd,lo,rec in rows:
    if st<pd.Timestamp("1968-01-01"): continue
    b=pub(spr,st,31); u=pub(F["UNRATE"],st,35); k=pub(F["ICSA"],st,5).rolling(4).mean(); y=(pub(F["GS10"],st,31).iloc[-1]-pub(F["TB3MS"],st,31).iloc[-1])
    k3=k.iloc[-1]/k.iloc[-52:].min()-1; ymin=(F["GS10"]-F["TB3MS"]).loc[:st].iloc[-18:].min()
    mt=c[:st]; m=mt.rolling(200).mean()
    out.append(dict(high=hd.date(),hit10=st.date(),days=(st-hd).days,worst=round(dd*100),low=lo.date(),spread=round(b.iloc[-1],2),spr_vs_12m_low=round(b.iloc[-1]-b.iloc[-12:].min(),2),claims_vs_low=round(k3*100),unemp=u.iloc[-1],u_up=round(u.iloc[-1]-u.iloc[-12:].min(),1),curve=round(y,1),curve_min18m=round(ymin,1),px_v200=round((mt.iloc[-1]/m.iloc[-1]-1)*100,1),slope200=round((m.iloc[-1]/m.iloc[-22]-1)*100,1)))
print(pd.DataFrame(out).to_string())
q=F["BAA10Y"]; print("BAA10Y now",q.tail(3).to_dict(),"12m low",q.iloc[-250:].min()); k=F["ICSA"].rolling(4).mean(); print("claims",k.iloc[-1],k.iloc[-52:].min(), "unrate",F["UNRATE"].tail(14).tolist(), "curve",(F["GS10"]-F["TB3MS"]).tail(18).round(2).tolist())
