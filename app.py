import json, os, logging
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path
import streamlit as st
from desk import desk
from panels import fundamentals, quant, study, research_notes, inventory, contracts
import pandas as pd
import plotly.graph_objects as go
import requests
import yfinance as yf
from engine import score,band,history,clean,paired,news_items

st.set_page_config(page_title='COPE Index | GoldenWater Data',layout='wide')
root=Path(__file__).resolve().parent
today=datetime.now(timezone.utc).date()
offline=os.environ.get('COPE_OFFLINE')=='1'
st.html("""<style>
.block-container{max-width:1220px;padding-top:3.5rem}
[data-testid=stMetric]{background:white;padding:14px 16px;border-radius:10px;border:1px solid #dfe7ec}
.hero{background:#102e41;color:white;padding:16px 26px;border-radius:14px;border-left:6px solid #39c1ac}
.brand{letter-spacing:2px;font-size:12px;color:#86dfd0;font-weight:650}
.hero strong{font-size:clamp(28px,4vw,38px);letter-spacing:-1px;display:block;margin:8px 0 0}
.hero small{color:#c9dfe8;font-size:16px}
</style><div class="hero"><div class="brand">GOLDENWATER DATA &nbsp; / &nbsp; ENERGY RESEARCH</div>
<strong>COPE Index</strong><small>Crude oil markets, policy &amp; hedging   /   3.0</small></div>""")
st.space('small')
try:
    records=history(json.loads((root/'reviews.json').read_text(encoding='utf8')),today)
except (OSError,ValueError,TypeError,KeyError,AttributeError):
    records={}
    st.warning('Review file unavailable or invalid. Scores are hidden pending review.')
@st.cache_data(ttl=900,show_spinner=False)
def news(query):
    response=requests.get('https://news.google.com/rss/search',params={'q':query+' when:7d','hl':'en-US','gl':'US','ceid':'US:en'},timeout=6)
    response.raise_for_status()
    return news_items(response.content,datetime.now(timezone.utc))

def attempt(func,key,empty):
    if offline:return empty
    try:return func(key)
    except Exception:
        logging.exception('Feed unavailable: %s',key)
        return empty

@st.cache_data(ttl=3600,show_spinner=False)
def all_prices():
    def fetch(symbol):
        try:return clean(yf.Ticker(symbol).history(start='2000-01-01',auto_adjust=False,timeout=7))
        except Exception:
            logging.exception('Price feed unavailable: %s',symbol)
            return pd.Series(dtype=float)
    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(fetch,('BZ=F','CL=F','DX-Y.NYB','^VIX')))


if offline:st.info('Offline mode · Open Hedge lab for the EIA research case. Live feeds are disabled.')
left,right=st.columns([5,1])
left.caption('MARKET SNAPSHOT   /   Daily closes   ·   USD per barrel   ·   May be delayed')
if right.button('Refresh feeds'):
    all_prices.clear()
    news.clear()
    inventory.clear()
    contracts.clear()

with st.spinner('Checking market data…'):
    b,w,dx,vx=[pd.Series(dtype=float) for _ in range(4)] if offline else all_prices()
if not offline and (b.empty or w.empty):st.warning('Some market data is unavailable. Missing prices are left blank.')
pair=paired(b,w)
def quote(col,label,x):
    if x.empty:
        col.metric(label,'—')
        return
    col.metric(label,f'${x.iloc[-1]:,.2f}',f'{x.iloc[-1]-x.iloc[-2]:+.2f} vs prior' if len(x)>1 else None,delta_color='off')
    day=x.index[-1].date()
    col.caption(f'{day:%d %b %Y}'+(' · Older than 4 days' if (today-day).days>4 else ''))
cols=st.columns(3)
for col,label,x in zip(cols,['Brent','WTI','Brent − WTI'],[b,w,pair.Spread]):quote(col,label,x)
if not offline and pair.empty:st.caption('Spread requires a shared trading date.')
if records:
    latest=next(iter(records))
    archived=(today-latest).days>7 or 'inferred' in records[latest]['basis'].lower()
    status='Historical review' if archived else 'Manual review'
    st.caption(f"{status} · {latest:%d %b %Y} · {score(records[latest]):.2f}/10   /   See Research archive for scoring dates and sources.")
market,risk,fund,lab,events,feeds,about=st.tabs(['Market data','Hedge lab','Fundamentals','Quant research','Event study','News monitor','Research archive'])
with risk:desk(pair)
with market:
    st.caption('Brent and WTI futures · Yahoo Finance via yfinance · Cached for up to one hour')
    if b.empty and w.empty:st.info('Open Hedge lab to explore the historical EIA case without a live feed.')
    if not (b.empty and w.empty):
        mode=st.radio('View',['Prices','Spread'],horizontal=True)
        frame=pair[['Spread']] if mode=='Spread' else pd.concat([b.rename('Brent'),w.rename('WTI')],axis=1).sort_index()
        span=st.select_slider('Calendar months',[1,3,6,12,36,60,'All'],value=12)
        if span!='All' and not frame.empty:frame=frame.loc[frame.index.max()-pd.DateOffset(months=span):]
        if not frame.empty:
            fig=go.Figure()
            for key,color in zip(frame.columns,['#007b74','#ad621b']):
                x=frame[key].dropna()
                if len(x):fig.add_scatter(x=x.index,y=x,name=key,line_color=color,mode='lines' if len(x)>1 else 'markers')
            fig.update_layout(height=345,hovermode='x unified',margin=dict(t=20,b=10,l=10,r=10),legend_orientation='h',yaxis_title='USD / bbl')
            st.plotly_chart(fig,width='stretch')
            st.download_button('Download displayed data',frame.to_csv(index_label='Date'),'cope_market.csv','text/csv')
macro={'DXY':dx,'VIX':vx}
data=pd.concat({'Brent':b,'WTI':w,**macro},axis=1).sort_index()
with fund:fundamentals(macro,today,offline)
with lab:quant(data)
with events:study(pair,records)
with feeds:
    st.caption('Google News RSS · Last seven days · UTC · Cache up to 15 minutes. Headlines are unverified and do not determine shipping status or the COPE score.')
    for col,name,query in zip(st.columns(2),['Supply and shipping','US energy policy'],['Hormuz tanker oil shipping','US crude oil energy policy']):
        col.subheader(name)
        items=attempt(news,query,None)
        if not items:col.caption('Feed unavailable.' if items is None else 'No recent headlines returned.')
        for stamp,title,url in items or []:
            col.caption(stamp[:16].replace('T',' ')+' UTC')
            col.link_button(title,url)
with about:
    if records:
        d=next(iter(records))
        if len(records)>1:
            d=st.selectbox('Assessment date',list(records))
        row=records[d]
        value=score(row)
        archive=(today-d).days>7 or d!=next(iter(records)) or 'inferred' in row['basis'].lower()
        left,right=st.columns([1,2.5])
        left.metric('Archived score' if archive else 'Analyst score',f'{value:.2f} / 10',help='Unrounded average of four analyst ratings.')
        right.subheader(f"{band(value)} risk · {d:%d %b %Y}")
        right.caption(row['basis'])
        if archive: right.warning('Historical assessment only. Market prices and headlines do not update this score.')
        else: right.caption('Manual assessment. Prices and headlines update separately.')
        for col,(name,item) in zip(st.columns(4),row['factors'].items()):
            col.caption(name)
            col.progress(item['score']/10,text=f"{item['score']} / 10 · {band(item['score'])}")
        with st.expander('Weight sensitivity · exclude one factor'):
            st.caption('Equal weights on the remaining three factors. This diagnostic does not change the official score. Check that the Iran and regional factors reference distinct disruptions.')
            st.dataframe(pd.DataFrame([{'Excluded':name,'Reweighted score':round((4*value-item['score'])/3,2),'Change':round((value-item['score'])/3,2)} for name,item in row['factors'].items()]),hide_index=True)
        with st.expander('Scoring method and original analyst notes'):
            st.write('Each factor contributes 25%. Low covers 1 to below 4, moderate 4 to below 7, high 7 to below 10, and extreme 10. This is a judgment of supply risk, not a price forecast.')
            st.caption('Original commentary is preserved as written. Claims have not been independently verified.')
            for name,item in row['factors'].items():
                st.markdown('**'+name+'**')
                st.text(item['note'])
                if 'source' in item:st.text(item['source'])
            if 'published_at' in row:st.text(row['published_at'])
            table=pd.DataFrame([{'date':day,'basis':r['basis'],'COPE':score(r),**{k:f['score'] for k,f in r['factors'].items()}} for day,r in records.items()])
            st.download_button('Download assessment history',table.to_csv(index=False),'cope_reviews.csv','text/csv')

    research_notes(records)
    st.subheader('Historical research')
    st.write('The original dashboard contained commentary from different dates. Older PMI figures, policy notes, conflict scenarios and comparative assessments are preserved in the source archive. They are excluded from current market readings.')
    st.download_button('Original dashboard source (.txt)',(root/'archive/original.py.txt').read_bytes(),'cope_original.txt')
    st.caption('Independent research by Zhuoqing Li · GoldenWater Data LLC')
