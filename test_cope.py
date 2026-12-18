import os, json, unittest
from datetime import date,datetime,timezone
from pathlib import Path
from unittest.mock import patch
import pandas as pd
from engine import score,band,clean,paired,history,news_items
from streamlit.testing.v1 import AppTest

class Tests(unittest.TestCase):
    def setUp(self):
        self.row=json.loads(Path('reviews.json').read_text())[0]
    def test_score(self):
        for factor in self.row['factors'].values():factor['score']=6
        self.assertEqual(score(self.row),6)
        next(iter(self.row['factors'].values()))['score']=10
        self.assertEqual(score(self.row),7)
        self.assertEqual([band(x) for x in [3.75,4,7,10]],['Low','Moderate','High','Extreme'])
    def test_invalid(self):
        next(iter(self.row['factors'].values()))['score']=11
        with self.assertRaises(ValueError):score(self.row)
    def test_dates(self):
        with self.assertRaises(ValueError):history([self.row]*2,date.max)
        with self.assertRaises(ValueError):history([self.row],date.min)
    def test_paired(self):
        x=clean(pd.DataFrame({'Close':[7,None,8,9]},index=pd.date_range('2026-01-01',periods=4,tz='US/Eastern')))
        self.assertEqual(paired(x,x.iloc[:1]+1).Spread.tolist(),[-1])
        self.assertTrue(paired(x.iloc[:1],x.iloc[1:]).empty)
    def test_news(self):
        item='<item><title>Énergy</title><pubDate>Thu, 05 Nov 2026 00:00:00 GMT</pubDate><link>https://news.google.com/x</link></item>'
        xml='<rss>'+item*2+'</rss>'
        self.assertEqual(len(news_items(xml,datetime(2026,11,6,tzinfo=timezone.utc))),1)
        self.assertFalse(news_items(xml,datetime(2026,11,15,tzinfo=timezone.utc)))
    def test_offline(self):
        with patch.dict(os.environ,COPE_OFFLINE='1'):
            app=AppTest.from_file('app.py').run(timeout=15)
            self.assertFalse(app.exception)
            self.assertEqual([x.value for x in app.metric][:3],['—']*3)
    def test_mock(self):
        df=pd.DataFrame({'Close':[11.,12.]},index=pd.date_range('2026-01-01',periods=2))
        with patch.dict(os.environ,COPE_OFFLINE='0'),patch('yfinance.Ticker') as ticker,patch('requests.get',side_effect=TimeoutError):
            ticker.return_value.history.return_value=df
            app=AppTest.from_file('app.py').run(timeout=15)
            self.assertFalse(app.exception)
            self.assertEqual(next(m.value for m in app.metric if m.label=='Brent − WTI'),'$0.00')
            app.radio[0].set_value('Spread').run()
            self.assertFalse(app.exception)
            self.assertTrue(any('Feed unavailable' in x.value for x in app.caption))
