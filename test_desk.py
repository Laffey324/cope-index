import os, unittest,json
from pathlib import Path
from datetime import datetime,timezone
from unittest.mock import patch
import pandas as pd
from streamlit.testing.v1 import AppTest
from desk import study_data
from hedge import fit,stress,evaluate,changes
from record_review import validate

class RiskTests(unittest.TestCase):
    def setUp(self):
        self.a,self.b=study_data()

    def test_case(self):
        s,p,h,n=evaluate(self.a,self.b)
        self.assertEqual((len(self.a),len(p),n),(489,245,13))
        self.assertAlmostEqual(h,.96727215,7)
        self.assertAlmostEqual(s.loc['Fitted','Variance cut %'],84.112858,5)
        self.assertEqual(round(s.loc['Full','ES ($)']),175692)
        self.assertEqual(round(s.loc['Selected','VaR ($)']),162400)

    def test_direction(self):
        self.assertEqual(stress(100000,1,.6,-7.5,-7.5),(-750000,-300000))
        self.assertEqual(stress(100000,-1,1,5,3),(-500000,-200000))
        pd.testing.assert_frame_equal(evaluate(self.a,self.b)[1],-evaluate(self.a,self.b,side=-1)[1])

    def test_lookahead(self):
        with self.assertRaises(ValueError):evaluate(self.a,self.a)
        self.assertEqual(evaluate(self.a,self.b*2)[2],fit(self.a))
        with self.assertRaises(ValueError):fit(self.a.assign(Hedge=1))

    def test_gaps(self):
        x=pd.DataFrame({'Exposure':[1,2,3],'Hedge':[4,4,5]},index=pd.to_datetime(['2023-02-02','2023-02-03','2023-03-02']))
        self.assertEqual(len(changes(x)),1)
        with self.assertRaises(ValueError):changes(pd.concat([x,x]))

    def test_review(self):
        row=json.loads(Path('reviews.json').read_text())[0]
        now=datetime(2026,11,5,tzinfo=timezone.utc)
        row['published_at']=now.isoformat()
        for item in row['factors'].values():item['source']='https://example.org'
        validate(row,row['factors'],now)
        item['source']=''
        with self.assertRaises(ValueError):validate(row,row['factors'],now)

    def test_controls(self):
        with patch.dict(os.environ,COPE_OFFLINE='1'):
            a=AppTest.from_file('app.py').run(timeout=15)
            a.selectbox[1].set_value('Buyer')
            a.slider[0].set_value(100)
            a.run()
            self.assertFalse(a.exception)
            self.assertEqual(next(x.value for x in a.metric if x.label=='Net P&L'),'+0 USD')
            a.selectbox[0].select_index(1).run()
            self.assertFalse(a.exception)
            self.assertTrue(any('Too few matched' in x.value for x in a.info))
