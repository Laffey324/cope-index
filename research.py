"""Numerical routines for the COPE research workbench."""
from io import BytesIO
import numpy as np
import pandas as pd

def eia_sheet(data,key):
    raw=pd.read_excel(BytesIO(data),sheet_name=1,header=None,engine='xlrd')
    if raw.iloc[1,1]!=key: raise ValueError('Unexpected EIA series')
    t=raw.iloc[3:,:2].copy()
    t.columns=['Date',key]
    t.Date=pd.to_datetime(t.Date,errors='coerce')
    t[key]=pd.to_numeric(t[key],errors='coerce')
    return t.dropna().set_index('Date')[key].sort_index()

def curve_frame(df,today):
    keys=['M1','M2','M3','M4']
    df=df[['Date']+keys].copy()
    df.Date=pd.to_datetime(df.Date,format='%Y-%m-%d',errors='raise')
    out=df.set_index('Date')[keys].apply(pd.to_numeric,errors='raise').sort_index()
    if out.empty or out.index.hasnans or not out.index.is_unique or out.index.max().date()>today or not np.isfinite(out.values).all():
        raise ValueError('Invalid curve')
    return out

def returns(frame):
    # Consecutive shared observations only. No filling across missing dates.
    a=frame.dropna().sort_index()
    prev=a.shift()
    days=a.index.to_series().diff().dt.days
    return np.log(a.where(a>0)/prev.where(prev>0)).where(days.between(1,5),axis=0).dropna()

def volatility(x,n):
    return returns(x.to_frame()).iloc[:,0].rolling(n).std(ddof=1)*np.sqrt(252)*100

def regress(r,y):
    x=r[['DXY','VIX']].to_numpy()
    design=np.column_stack([np.ones(len(x)),x])
    if len(x)<30 or np.linalg.matrix_rank(design)<3 or r[y].std()<1e-12:return None
    target=r[y].to_numpy()
    beta=np.linalg.lstsq(design,target,rcond=None)[0]
    err=target-design@beta
    return (*beta,1-err@err/np.sum((target-target.mean())**2))

def event(prices,day,n):
    p=prices[['Brent','WTI']].dropna().sort_index()
    d=pd.Timestamp(day)
    k=p.index.searchsorted(d)
    if k<1 or k>=len(p) or (p.index[k]-d).days>4 or (p.index[k]-p.index[k-1]).days>5:
        raise ValueError('No nearby event or baseline')
    a=p.iloc[max(k-n,0):k+n+1]
    if (a<=0).any().any() or a.index.to_series().diff().dt.days.gt(5).any():
        raise ValueError('Nonpositive price or data gap')
    out=(a/p.iloc[k-1]-1)*100
    out.insert(0,'Session',np.arange(max(-n,-k),len(a)+max(-n,-k)))
    return out

def stock_change(s):
    if len(s)>=2 and (s.index[-1]-s.index[-2]).days==7:return s.iloc[-1]-s.iloc[-2]
    return None
