import json
import unittest
import numpy as np
import pandas as pd
from src.features.engineered import seasonal,ratio_change,yoy3,group_change,RESULTS,OUT
from src.common import ROOT

class Formulas(unittest.TestCase):
    def setUp(self):self.grid=pd.period_range('2000-01','2010-12',freq='M')
    def test_seasonal_exact_prior_years_and_minimum(self):
        s=pd.Series(10.,index=self.grid);s.loc['2003-01']=40.
        mean,count=seasonal(s)
        self.assertEqual(mean.loc['2003-01'],10)
        self.assertTrue(np.isnan(mean.loc['2002-01']))
        self.assertEqual(ratio_change(s,mean).loc['2003-01'],300)
        self.assertEqual(count.loc['2003-01'],3)
    def test_future_independence(self):
        s=pd.Series(np.arange(len(self.grid),dtype=float)+1,index=self.grid)
        for function in [lambda x:seasonal(x)[0],yoy3,lambda x:group_change(pd.DataFrame({'USA':x,'CAN':x*2}))]:
            expected=function(s);edited=s.copy();edited.loc['2007-02':]=99999
            pd.testing.assert_series_equal(expected.loc[:'2007-01'],function(edited).loc[:'2007-01'])
    def test_yoy_complete_window_and_zero(self):
        s=pd.Series(10.,index=self.grid);s.loc['2001-01':'2001-03']=20.
        self.assertEqual(yoy3(s).loc['2001-03'],100)
        s.loc['2000-02']=np.nan;self.assertTrue(np.isnan(yoy3(s).loc['2001-03']))
        self.assertTrue(np.isnan(ratio_change(pd.Series([1.]),pd.Series([0.])).iloc[0]))
    def test_fixed_membership_and_units(self):
        frame=pd.DataFrame({'USA':[1,1,1,2,2,2],'CAN':[3,3,3,4,4,4]},index=self.grid[:6])
        self.assertEqual(group_change(frame).iloc[-1],2.)
        frame.iloc[1,1]=np.nan;self.assertTrue(np.isnan(group_change(frame).iloc[-1]))
        self.assertAlmostEqual((310.-279.)/31.,1.)
    def test_break_boundaries(self):
        s=pd.Series(10.,index=self.grid)
        mean,_=seasonal(s,['2005-01'])
        self.assertTrue(np.isnan(mean.loc['2007-01']))
        self.assertEqual(mean.loc['2008-01'],10.)
        result=yoy3(s,['2005-01'])
        self.assertTrue(np.isnan(result.loc['2006-02']))
        self.assertEqual(result.loc['2006-03'],0.)
    def test_calendar_gaps_never_bridge_windows(self):
        s=pd.Series(10.,index=self.grid,name='named_input').drop(pd.Period('2000-02'))
        self.assertTrue(np.isnan(yoy3(s).loc['2001-03']))
        frame=pd.DataFrame({'USA':range(6),'CAN':range(6)},index=self.grid[:6]).drop(self.grid[1])
        self.assertTrue(np.isnan(group_change(frame).iloc[-1]))
        mean,_=seasonal(s,['2005-01'])
        self.assertTrue(np.isnan(mean.loc['2007-01']))

class LiveArtifacts(unittest.TestCase):
    def test_forecast_exclusion_and_feature_registration(self):
        fm=pd.read_csv(RESULTS/'tables/engineered_feature_manifest.csv')
        self.assertEqual(set(fm.number),set(range(1,22)))
        self.assertTrue(fm.numeric_months.gt(0).all())
        self.assertFalse(fm.feature.str.contains('price|wti|target').any())
        matrix=pd.read_csv(OUT/'monthly_model_matrix.csv',index_col='month')
        self.assertTrue(matrix.loc['2025-01':,'global_liquids_balance_mbd'].isna().all())
        audit=pd.read_csv(OUT/'steo_observation_audit.csv')
        self.assertTrue(audit.query("series_id == 'STEO.PATC_WORLD.M' and month == '2025-01'").observation_type.eq('forecast_excluded').all())
        self.assertFalse(matrix.index.duplicated().any())
    def test_fold_preprocessing_and_common_samples(self):
        from src.feature_pipeline import checks
        checks()
    def test_exact_live_source_transforms(self):
        context=pd.read_csv(OUT/'all_source_context_and_features.csv',index_col='month')
        self.assertAlmostEqual(context.loc['2020-04','crude_stock_build_mbd'],(529.035-483.341)/30)
        self.assertAlmostEqual(context.loc['2020-04','geopolitical_acts_log1p'],np.log1p(context.loc['2020-04','GPRA_raw']))
        self.assertAlmostEqual(context.loc['2020-04','global_liquids_balance_mbd'],context.loc['2020-04','global_liquids_production_raw']-context.loc['2020-04','global_liquids_consumption_raw'])
        s=context.broad_dollar_index_raw
        self.assertAlmostEqual(context.loc['2006-02','broad_dollar_month_change_pct'],100*(s.loc['2006-02']/s.loc['2006-01']-1))

if __name__=='__main__':unittest.main()
