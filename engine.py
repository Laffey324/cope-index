from datetime import date, datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
import pandas as pd
import numpy as np

def score(review):
    factors = review['factors']
    if not isinstance(factors,dict) or len(factors)!=4:
        raise ValueError('Expected four factors')
    values = [f['score'] for f in factors.values()]
    if not all(type(x) is int and 1<=x<=10 for x in values):
        raise ValueError('Scores must be integers between 1 and 10')
    return sum(values)/4

def band(x):
    return 'Extreme' if x==10 else 'High' if x>=7 else 'Moderate' if x>=4 else 'Low'

def history(rows,today):
    if not rows: raise ValueError('Missing assessments')
    out={}
    for row in rows:
        d=date.fromisoformat(row['date'])
        if d>today or d in out: raise ValueError('Future or duplicate review date')
        score(row)
        if not row['basis'].strip() or not all(f['note'].strip() for f in row['factors'].values()):
            raise ValueError('Missing rationale')
        out[d]=row
    return dict(sorted(out.items(),reverse=True))

def clean(df):
    if df.empty or 'Close' not in df: return pd.Series(dtype=float)
    x=pd.to_numeric(df['Close'],errors='coerce').replace([np.inf,-np.inf],np.nan).dropna()
    x.index=pd.DatetimeIndex(x.index).tz_localize(None).normalize()
    x=x[x.index.notna()]
    return x[~x.index.duplicated(keep='last')].sort_index()

def paired(brent,wti):
    p=pd.concat([brent.rename('Brent'),wti.rename('WTI')],axis=1,join='inner').dropna().sort_index()
    p['Spread']=p.Brent-p.WTI
    return p

def news_items(xml,now):
    seen=set()
    result=[]
    for item in ET.fromstring(xml).findall('.//item'):
        title=item.findtext('title','').strip()
        link=item.findtext('link','').strip()
        try:
            url=urlsplit(link)
            d=parsedate_to_datetime(item.findtext('pubDate',''))
            if not d.tzinfo or not now-timedelta(days=7)<=d<=now: continue
        except (ValueError,TypeError,OverflowError): continue
        if not title or title.casefold() in seen or url.scheme!='https' or url.hostname!='news.google.com': continue
        seen.add(title.casefold())
        result.append((d.astimezone(timezone.utc).isoformat(),title,link))
    return sorted(result,reverse=True)[:6]
