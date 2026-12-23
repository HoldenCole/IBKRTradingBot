"""Entry 140 (descriptive). Argument: a folder holding FRED CSVs BAA GS10 ICSA UNRATE TB3MS BAA10Y (fredgraph.csv?id=SERIES). Data as revised."""
import sys; sys.path.insert(0, __file__.rsplit("/research/", 1)[0])
import pandas as pd
from research.mod_max import go, setup
from research.swing.data import fetch_ohlc
c=fetch_ohlc("^GSPC","1985-01-01")["close"].dropna(); era=setup(); tb=pd.read_csv(sys.argv[1]+"/TB3MS.csv",index_col=0,parse_dates=True).iloc[:,0]
R={(n,t):go(e,("P",) if t=="CONS" else (),tier=t) for n,e in era.items() for t in ("CONS","MOD","AGG","VAGG")}
ev=[("1987-08-25","1987-10-15","1987-12-04"),("1990-07-16","1990-08-17","1990-10-11"),("1997-10-07","1997-10-27","1997-10-27"),("1998-07-17","1998-08-14","1998-08-31"),("1999-07-16","1999-09-29","1999-10-15"),("2000-03-24","2000-04-14","2002-10-09"),("2007-10-09","2007-11-26","2009-03-09"),("2015-05-21","2015-08-24","2016-02-11"),("2018-01-26","2018-02-08","2018-02-08"),("2018-09-20","2018-11-23","2018-12-24"),("2020-02-19","2020-02-27","2020-03-23"),("2022-01-03","2022-02-22","2022-10-12"),("2025-02-19","2025-03-13","2025-04-08"),("2026-10-06","2026-11-20","2026-12-15"),("2026-10-06","2026-11-20","2026-12-21")]
for h,k,l in ev:
    n="1987-2006" if h<"2007" else "2007-2026"; o=[]
    for t in ("CONS","MOD","AGG","VAGG"):
        r=R[n,t].loc[h:l].iloc[1:]; q=(1+r).cumprod(); o.append(f"{t} {q.iloc[-1]-1:+.0%}/{min(0,(q/q.cummax().clip(lower=1)-1).min()):.0%}")
    b=tb[tb.index<=k]; print(h,l,f"S&P {c[l]/c[h]-1:+.0%}"," ".join(o),"tbill 12m chg",round(b.iloc[-1]-b.iloc[-13],2))
for k in ("1968-03-05","1969-06-19","1973-04-27","1981-08-24","1984-02-13","1990-01-30"): b=tb[tb.index<=k]; print(k,"tbill 12m",round(b.iloc[-1]-b.iloc[-13],2))
