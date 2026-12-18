"""Historical price-change study. No live trading or portfolio accounting."""
import numpy as np
import pandas as pd
from math import ceil

def changes(prices):
    p=prices[['Exposure','Hedge']].sort_index()
    if not isinstance(p.index,pd.DatetimeIndex) or p.index.hasnans or not p.index.is_unique:
        raise ValueError('Use unique calendar dates.')
    p=p.dropna()
    if not np.isfinite(p.to_numpy()).all():
        raise ValueError('Invalid prices.')
    return p.diff().loc[p.index.to_series().diff().dt.days.between(1,5)].round(8)

def fit(train):
    v=train.Hedge.var()
    if len(train)<60 or not np.isfinite(v) or v<1e-12:
        raise ValueError('Need 60 or more training changes and nonconstant hedge prices.')
    return train.Exposure.cov(train.Hedge)/v

def stress(q,side,h,spot_move,future_move):
    raw=side*q*spot_move
    return raw,raw-side*q*h*future_move

def evaluate(train,test,q=100000,side=1,ratio=.6,level=95):
    if len(test)<60 or train.empty or train.index.max()>=test.index.min():
        raise ValueError('Separate the training and evaluation dates.')
    if test.Exposure.var()<1e-12 or not np.isfinite(test.values).all():
        raise ValueError('Insufficient price variation.')
    if not (0<=ratio<=1 and side in (-1,1) and q>0 and level in (95,99)):
        raise ValueError('Invalid risk inputs.')
    beta=fit(train)
    ratios={'Unhedged':0,'Selected':ratio,'Full':1,'Fitted':np.clip(beta,0,1)}
    pnl=pd.DataFrame({k:side*q*(test.Exposure-h*test.Hedge) for k,h in ratios.items()})
    losses=-pnl
    n=ceil(len(test)*(100-level)/100)
    stats=pd.DataFrame({'Hedge %':pd.Series(ratios)*100,
        'Volatility ($)':pnl.std(),'Variance cut %':100*(1-pnl.var()/pnl.Unhedged.var()),
        'VaR ($)':losses.quantile(level/100,interpolation='higher'),
        'ES ($)':losses.apply(lambda x:x.nlargest(n).mean()),'Worst loss ($)':losses.max()})
    return stats,pnl,beta,n
