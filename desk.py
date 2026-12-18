from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from hedge import changes,evaluate,stress

ROOT=Path(__file__).resolve().parent
def study_data():
    a=pd.read_csv(ROOT/'brent_wti_changes.csv',index_col=0,parse_dates=True)
    return a.loc[:'2022'],a.loc['2023']

def desk(pair):
    st.subheader('Hedge lab')
    st.caption('A fixed barrel exposure · USD · Historical scenarios only')
    source=st.selectbox('Study',['Brent spot vs WTI futures · EIA case','Brent vs WTI futures · Market feed'])
    if source.startswith('Brent spot'):
        train,test=study_data()
        st.caption('Europe Brent FOB (RBRTE) and Cushing WTI contract 1 (RCLC1) · Static 2021–23 sample')
        report=ROOT/'COPE_Hedge_Study.pdf'
        if report.is_file():st.download_button('Read the two-page study',report.read_bytes(),report.name,'application/pdf')
    else:
        if len(pair)<253:
            st.info('Too few matched prices. Choose the EIA case for offline research.')
            return
        a=changes(pair[['Brent','WTI']].set_axis(['Exposure','Hedge'],axis=1)).tail(756)
        train,test=a.iloc[:-126],a.iloc[-126:]
        st.caption('Yahoo Finance BZ=F vs CL=F · Latest 126 changes held out. Both legs are futures proxies.')
    c,d,e,f=st.columns(4)
    side=1 if c.selectbox('Exposure',['Producer','Buyer'])=='Producer' else -1
    q=d.number_input('Barrels',100,10000000,100000,100)
    h=e.slider('Selected hedge (%)',0,100,60)/100
    level=f.selectbox('Confidence (%)',[95,99])
    try:stats,pnl,beta,n=evaluate(train,test,q,side,h,level)
    except ValueError as exc:
        st.warning(str(exc))
        return
    st.caption(f'Fit {train.index[0]:%b %Y} – {train.index[-1]:%b %Y} ({len(train)})   •   Test {test.index[0]:%d %b %Y} – {test.index[-1]:%d %b %Y} ({len(test)})')
    a,b,c=st.columns(3)
    a.metric('Fitted hedge',f"{stats.loc['Fitted','Hedge %']:.2f}%")
    b.metric('Selected · variance cut',f"{stats.loc['Selected','Variance cut %']:.1f}%")
    c.metric(f'Selected · {level}% ES',f"${stats.loc['Selected','ES ($)']:,.0f}")
    st.caption(f'Expected shortfall averages the {n} largest losses. Small tails are sensitive to individual dates.')
    fig=go.Figure()
    for k,color in [('Unhedged','#879da9'),('Selected','#007b74'),('Fitted','#b56a1a')]:
        fig.add_scatter(x=pnl.index,y=pnl[k],name=k,mode='lines',line=dict(color=color,width=1.4))
    fig.update_layout(height=310,hovermode='x unified',legend_orientation='h',margin=dict(l=6,r=8,t=10,b=10),yaxis_title='P&L per interval · USD')
    st.plotly_chart(fig,width='stretch')
    st.dataframe(stats.style.format('{:,.2f}'),width='stretch')
    st.caption('Volatility is the sample standard deviation of P&L. Loss metrics use positive values for losses. Full hedging can leave substantial basis risk.')
    a,b=st.columns(2)
    a.download_button('Download risk table',stats.to_csv(index_label='Strategy'),'cope_risk.csv')
    b.download_button('Download interval P&L',pd.concat([test,pnl],axis=1).to_csv(index_label='Date'),'cope_pnl.csv')
    st.subheader('Basis stress')
    st.caption('Change each price independently. The stress uses your selected hedge, not the fitted ratio.')
    a,b=st.columns(2)
    move=a.number_input('Brent move · USD/bbl',-100.,100.,-7.5*side,.25,key=f'brent{side}')
    hedge=b.number_input('WTI move · USD/bbl',-100.,100.,-7.5*side,.25,key=f'wti{side}')
    raw,net=stress(q,side,h,move,hedge)
    a,b,c=st.columns(3)
    for col,label,m in zip((a,b,c),['Exposure P&L','Hedge P&L','Net P&L'],[raw,net-raw,net]):col.metric(label,f'{m:+,.0f} USD')
    with st.expander('Method and limitations'):
        st.write(f'Raw minimum-variance ratio = Cov(ΔBrent, ΔWTI) / Var(ΔWTI) = {beta:.5f}. The fitted hedge is limited to 0–100%. It stays fixed throughout the test.')
        st.write('Producer P&L = barrels × (ΔBrent − hedge fraction × ΔWTI). Buyer signs reverse. Variance cut = 1 − hedged variance / unhedged variance. VaR uses the higher empirical quantile.')
        st.write('Changes span consecutive common observations up to five calendar days apart. Different closing times and contract rolls affect results. Continuous barrel equivalents exclude contract rounding, costs, margin, financing and execution. No trading recommendation.')
