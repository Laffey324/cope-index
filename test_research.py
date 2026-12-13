import unittest
import numpy as np
import pandas as pd
from datetime import date
from research import returns,volatility,regress,event,stock_change,curve_frame,eia_sheet

class ResearchTests(unittest.TestCase):
    def setUp(self):
        self.days=pd.date_range('2026-01-01',periods=50)
        self.df=pd.DataFrame({'Brent':np.arange(50)+100.,'WTI':np.arange(50)+90.},index=self.days)
    def test_gaps(self):
        a=self.df.copy()
        a.loc[self.days[2],'Brent']=-1
        a=a.drop(self.days[4:14])
        r=returns(a)
        for i in (2,3,14):self.assertNotIn(self.days[i],r.index)
    def test_vol(self):
        v=volatility(self.df.Brent,20)
        self.assertAlmostEqual(v.loc[self.days[20]],np.std(np.diff(np.log(np.arange(100,121))),ddof=1)*np.sqrt(252)*100)
    def test_fit(self):
        r=self.df.copy()
        r['DXY']=np.sin(np.arange(50))
        r['VIX']=np.cos(np.arange(50))
        r.Brent=0.1+0.4*r.DXY-1.3*r.VIX
        np.testing.assert_allclose(regress(r,'Brent'),[0.1,0.4,-1.3,1])
        r.VIX=r.DXY
        self.assertIsNone(regress(r,'Brent'))
    def test_anchor(self):
        a=event(self.df.drop(self.days[5]),self.days[5],5)
        self.assertEqual(a.loc[self.days[6],'Session'],0)
        self.assertAlmostEqual(a.loc[self.days[4],'WTI'],0)
        self.assertAlmostEqual(a.loc[self.days[6],'Brent'],200/104)
    def test_partial(self):
        a=event(self.df,self.days[-1],5)
        self.assertEqual(a.Session.max(),0)
    def test_week(self):
        self.assertIsNone(stock_change(self.df.WTI))
        self.assertEqual(stock_change(self.df.WTI.iloc[::7]),7)
    def test_curve(self):
        a=pd.DataFrame([['2020-02-01',1,2,3,4]],columns='Date M1 M2 M3 M4'.split())
        self.assertEqual(curve_frame(a,date.today()).iloc[0].M4,4)
        with self.assertRaises(ValueError):curve_frame(pd.concat([a,a]),date.today())
        with self.assertRaises(ValueError):curve_frame(a,date(2010,1,1))
