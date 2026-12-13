import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import requests
from concurrent.futures import ThreadPoolExecutor
from research import eia_sheet,curve_frame,returns,volatility,regress,event,stock_change
from engine import score

BASE='https://www.eia.gov/dnav/pet/hist_xls/'
COLORS=['#007b74','#bd6c19','#3859a8','#805396']

@st.cache_data(ttl=21600,show_spinner=False)
def inventory():
    r=requests.get(BASE+'WCESTUS1w.xls',timeout=9)
    r.raise_for_status()
    return eia_sheet(r.content,'WCESTUS1')/1000

def get_contract(i):
    key=f'RCLC{i}'
    r=requests.get(BASE+key+'d.xls',timeout=9)
    r.raise_for_status()
    return eia_sheet(r.content,key).rename(f'M{i}')

@st.cache_data(ttl=86400,show_spinner=False)
def contracts():
    with ThreadPoolExecutor(4) as pool:
        return pd.concat(list(pool.map(get_contract,range(1,5))),axis=1,join='inner').dropna()

def plot(table,unit,key,marker=False):
    fig=go.Figure()
    for (name,series),color in zip(table.items(),COLORS):
        fig.add_scatter(x=table.index,y=series,name=name,line_color=color,mode='lines+markers' if marker else 'lines',hovertemplate='%{y:.2f}')
    fig.update_layout(height=310,yaxis_title=unit,hovermode='x unified',margin=dict(t=12,l=8,r=8,b=10),legend_orientation='h')
    st.plotly_chart(fig,key=key,width='stretch')

def download(frame,name):
    st.download_button('Download '+name.replace('_',' '),frame.to_csv(index_label='Date'),name+'.csv','text/csv')

def fundamentals(macro,today,offline):
    st.subheader('US commercial crude stocks')
    st.caption('EIA · WCESTUS1 · Excludes the Strategic Petroleum Reserve · Week ending, not publication date')
    try:
        s=None if offline else inventory()
    except Exception:s=None
    c=st.columns(3)
    if s is not None and len(s):
        d=s.index[-1].date()
        change=stock_change(s)
        c[0].metric('Inventory · million bbl',f'{s.iloc[-1]:,.3f}',None if change is None else f'{change:+.3f} vs prior week',delta_color='off')
        c[0].caption(f'{d:%d %b %Y}'+(' · Stale' if (today-d).days>14 else ''))
    else:c[0].info('EIA data unavailable.')
    for col,(name,x) in zip(c[1:],macro.items()):
        if x.empty:col.info(name+' unavailable.');continue
        col.metric(name+' · index points',f'{x.iloc[-1]:,.2f}')
        d=x.index[-1].date()
        col.caption(f'{d:%d %b %Y}'+(' · Stale' if (today-d).days>4 else ''))
    if s is not None and len(s):
        n=st.radio('Inventory history in years',[1,3,5,10],horizontal=True,index=1)
        a=s.loc[s.index[-1]-pd.DateOffset(years=n):].to_frame('Commercial stocks')
        a['13-week average']=s.rolling(13).mean()
        plot(a,'Million barrels','stocks')
        download(a,'inventory')
    st.caption('DXY and VIX via Yahoo Finance. EIA inventory is cached for six hours. Weekly stocks are excluded from daily regressions to avoid treating the observation date as the release date.')
    st.divider()
    st.subheader('WTI futures curve')
    st.caption('Four nearby contracts · M1 is the nearest maturity. A curve compares different expiries on one date.')
    source=st.radio('Curve source',['EIA historical series','Upload a CSV'],horizontal=True)
    if source.startswith('EIA'):
        st.caption('RCLC1–RCLC4 · Historical only. The last shared observation in the tested files was 5 Apr 2024.')
        if offline or not st.checkbox('Load historical contract data'):return
        try:t=contracts()
        except Exception:st.info('Historical contracts unavailable.');return
    else:
        f=st.file_uploader('USD per barrel · Date (YYYY-MM-DD), M1, M2, M3, M4',type='csv')
        if not f:return
        try:t=curve_frame(pd.read_csv(f),today)
        except (ValueError,KeyError,TypeError):st.error('Check dates, duplicates, column names and prices.');return
    if t.empty:st.info('No common date.');return
    d=st.date_input('Curve as of',value=t.index.max().date(),min_value=t.index.min().date(),max_value=t.index.max().date(),key='curve_'+source)
    if not d:return
    row=t.loc[:pd.Timestamp(d)].iloc[-1]
    spread=row.M1-row.M4
    label='Backwardation' if spread>0 else 'Contango' if spread<0 else 'Flat endpoints'
    st.write(f'{row.name:%d %b %Y} · {label} · M1 minus M4 = {spread:+.2f} USD/bbl')
    plot(row.to_frame('WTI'),'USD per barrel','curve',True)
    download(t,'contract_history')

def quant(df):
    st.subheader('Realized volatility')
    opts=[k for k in ['Brent','WTI'] if df[k].count()>=22]
    if not opts:st.info('More oil price history is needed.');return
    c1,c2,c3=st.columns(3)
    asset=c1.selectbox('Benchmark',opts)
    n=c2.selectbox('Volatility window',[10,20,60],index=1)
    length=c3.selectbox('Lookback · returns',[63,126,252,504],index=2)
    v=volatility(df[asset].dropna(),n).dropna().tail(length)
    if not v.empty:
        st.write(f'{asset} · {v.iloc[-1]:.1f}% annualized · {v.index[-1]:%d %b %Y}')
        plot(v.to_frame(asset),'Annualized %','vol')
        download(v.to_frame('Annualized_pct'),'volatility')
    else:st.info('Insufficient observations for this window.')
    st.caption('Sample standard deviation of daily log returns × √252. Rolling windows use valid observations. Futures rolls can affect results.')
    st.divider()
    st.subheader('Cross-market correlations')
    active=df.loc[:,df.count()>=31]
    r=returns(active).tail(length)
    if len(r)<30 or len(r.columns)<2:st.info('Not enough joint returns.');return
    st.caption(f'{len(r)} matched returns · {r.index.min():%d %b %Y} – {r.index.max():%d %b %Y} · Pearson correlation')
    corr=r.corr()
    fig=go.Figure(go.Heatmap(x=corr.columns,y=corr.index,z=corr.values,zmin=-1,zmax=1,colorscale=['#bf6922','#f3f6f7','#007369'],texttemplate='%{z:.2f}',showscale=False))
    fig.update_layout(height=275,yaxis_autorange='reversed',margin=dict(t=8,b=12,l=5,r=8))
    st.plotly_chart(fig,width='stretch')
    download(r,'matched_log_returns')
    st.subheader('Dollar and equity volatility exposure')
    fit=regress(r,asset) if {asset,'DXY','VIX'}<=set(r) else None
    if fit is None:st.info('Regression needs nonconstant oil returns and two independent factors.');return
    a,dx,vx,r2=fit
    for col,label,num in zip(st.columns(3),['DXY beta','VIX beta','R²'],[dx,vx,r2]):col.metric(label,f'{num:.3f}')
    st.caption(f'OLS with intercept {a*100:.4f}% · A 1% DXY move is associated with a {dx:+.2f}% {asset} move holding VIX returns constant. Same-period association only. Shared dates can have different closing times.')

    if len(r.columns)==4: memo(df,asset,length,n)

def study(pair,records):
    st.subheader('Event window')
    st.caption('Select any date. Day 0 is the first shared session on or after it. All changes use the preceding shared close as the baseline. These are raw moves, not abnormal returns or causal effects.')
    if len(pair)<2:st.info('Both oil series are required.');return
    start,end=pair.index[1].date(),pair.index[-1].date()
    default=next((d for d in records if start<=d<=end),pair.index[max(1,len(pair)-21)].date())
    day=st.date_input('Reference date',value=default,min_value=start,max_value=end)
    n=st.radio('Sessions on either side',[5,10,20],index=1,horizontal=True)
    if not day:return
    try:a=event(pair,day,n)
    except ValueError:st.warning('This window contains a gap or a nonpositive price. Choose another date.');return
    anchor=a.index[a.Session==0][0]
    st.write(f'Day 0 · {anchor:%d %b %Y}   /   Baseline · {a.index[a.Session==-1][0]:%d %b %Y}')
    if day in records:st.caption(records[day]['basis'])
    if len(a)<2*n+1:st.warning('Partial window. No observations have been projected.')
    plot(a.set_index('Session'),'Change from day −1 (%)','event',True)
    download(a,'event_window')

def research_notes(records):
    st.subheader('COPE assessment history')
    if not records:st.info('No valid assessments.');return
    a=pd.DataFrame([{'date':d,'Score':score(r)} for d,r in records.items()]).set_index('date').sort_index()
    if len(a)>1:plot(a,'Score out of 10','scores',True)
    else:st.info('Only one archived assessment is available. A historical trend and predictive backtest cannot be established.')
    st.caption('No synthetic scores or forward filling. Predictive testing would require time-stamped reviews available before each forecast and a separate evaluation period.')
    with st.expander('Methods and data sources'):
        st.write('Prices use unadjusted daily observations. Each return panel first aligns valid closing prices on common calendar dates. Log returns exclude nonpositive endpoints and gaps longer than five calendar days. One missing source may reduce the correlation matrix. OLS requires at least 30 common returns.')
        st.markdown('[EIA weekly stocks]('+BASE+'WCESTUS1w.xls) · '+' · '.join(f'[WTI M{i}]({BASE}RCLC{i}d.xls)' for i in range(1,5)))
        st.write('Yahoo Finance symbols: BZ=F, CL=F, DX-Y.NYB and ^VIX. Contract rolls and differing market hours limit interpretation.')

def memo(df,asset,length,n):
    x=returns(df).tail(length)
    if len(x)<30:return
    fit=regress(x,asset)
    if fit is None:return
    a,b,c,r2=fit
    vol=volatility(df[asset].dropna(),n).dropna()
    if vol.empty:return
    pct=x[asset].corr(x['WTI' if asset=='Brent' else 'Brent'])
    note=f"""# {asset} | Cross-market research brief

GoldenWater Data · COPE Index · Calculated summary

## Sample

{x.index[0]:%d %b %Y} to {x.index[-1]:%d %b %Y} · {len(x)} matched returns.

## Risk and co-movement

The {n}-observation realized volatility of {asset} was {vol.iloc[-1]:.1f}% annualized on {vol.index[-1]:%d %b %Y}.
Brent and WTI log returns had a correlation of {pct:.3f} in the matched sample.

## Factor model

The fitted model explained {r2:.1%} of the sample variation in {asset} returns.
A 1% increase in DXY was associated with an approximately {b:+.2f}% change in {asset}, holding the VIX return fixed.
A 1% increase in VIX was associated with an approximately {c:+.2f}% change in {asset}, holding the DXY return fixed.
The daily intercept was {a*100:+.4f}%.

## Interpretation

These estimates describe concurrent moves. They do not establish causation or forecast future returns.
The COPE analyst score is excluded. There is insufficient recorded history to test its predictive power.

## Data and method

Yahoo Finance via yfinance, BZ=F, CL=F, DX-Y.NYB and ^VIX. Ordinary least squares with intercept on log returns. All four markets must have observations on both shared dates. Excludes nonpositive endpoints and gaps over five calendar days. Volatility uses the selected contract series independently, with sample standard deviation scaled by the square root of 252. Futures rolls, provisional closes and different trading hours may affect the results.
"""
    st.download_button('Download research brief',note,f'COPE_{asset}_{x.index[-1]:%Y%m%d}.md','text/markdown')
