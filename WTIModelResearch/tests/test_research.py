import json
import unittest
import numpy as np
import pandas as pd
from src.common import ROOT,config
from src.integration.target import monthly_target,parse_daily_html
from src.integration.snapshots import select_rows
from src.features.build import weekly_month_end,adjacent_change,year_change
from src.modeling.models import fit_predict,eligible_features
from src.modeling.experiment import split_year,annual_predictions
from src.evaluation.metrics import direction,metrics

class ResearchChecks(unittest.TestCase):
    def test_monthly_daily_mean_preserves_negative_and_rejects_unfinished(self):
        d=pd.DataFrame({'date':pd.to_datetime(['2020-02-27','2020-02-28','2020-03-02','2020-03-03']),'price':[-10.,30.,0.,20.]})
        t=monthly_target(d,'2020-03-10',0,7)
        self.assertEqual(t.loc['2020-02','wti_price'],10.)
        self.assertEqual(t.loc['2020-02','daily_count'],2)
        self.assertEqual(t.loc['2020-02','weekdays'],20)
        self.assertEqual(t.loc['2020-02','reported_nonpositive_count'],1)
        self.assertTrue(t.loc['2020-02','eligible_target'])
        self.assertFalse(t.loc['2020-03','eligible_target'])
        with self.assertRaises(ValueError): monthly_target(pd.concat([d,d.iloc[:1]]),'2020-03-10')

    def test_material_incompleteness_and_source_missing_not_zero(self):
        d=pd.DataFrame({'date':pd.to_datetime(['2020-02-03','2020-02-04','2020-02-28']),'price':[10.,np.nan,20.]})
        t=monthly_target(d,'2020-03-10')
        self.assertEqual(t.loc['2020-02','wti_price'],15.)
        self.assertEqual(t.loc['2020-02','daily_count'],2)
        self.assertTrue(t.loc['2020-02','materially_incomplete'])

    def test_stock_not_flow_next_month_never_used_latest_missing_retained(self):
        d=pd.DataFrame({'observation_period':['2020-01-24','2020-01-31','2020-02-07'], 'inventory_million_barrels':[100.,np.nan,500.]})
        out=weekly_month_end(d)
        self.assertTrue(pd.isna(out.loc['2020-01','inventory_million_barrels']))
        self.assertEqual(out.loc['2020-01','measurement_date'],pd.Timestamp('2020-01-31'))
        self.assertEqual(out.loc['2020-01','days_from_month_end'],0)
        self.assertEqual(out.loc['2020-02','inventory_million_barrels'],500.)
        with self.assertRaises(ValueError): weekly_month_end(d,'flow')
        with self.assertRaises(ValueError): weekly_month_end(pd.concat([d,d.iloc[:1]]))

    def test_overlap_exclusion_country_aliases_and_mass_rates(self):
        f=config('features')
        supply=pd.DataFrame(dict(country_id=['USA','USA','WP27','USA'],product_definition=['crude_plus_lease_condensate']*3+['total_liquids'],entity_type=['country','group','group','country']))
        self.assertEqual(len(select_rows('supply',supply,f)),1)
        demand=pd.DataFrame(dict(geography_id=['JP','JP','US','JP'],series_id=['TOTPRODS.TOTDEMO.KBD','TOTPRODS.TOTDEMO.KTONS','TOTPRODS.TOTDEMO.KBD','GASOLINE.TOTDEMO.KBD'],original_unit=['KBD','KTONS','KBD','KBD']))
        self.assertEqual(len(select_rows('demand_intl',demand,f)),1)

    def test_spacing_and_definition_break_changes(self):
        s=pd.Series([10.,15.,20.],index=pd.PeriodIndex(['2020-01','2020-03','2020-04'],freq='M'))
        self.assertTrue(pd.isna(adjacent_change(s).iloc[1]))
        self.assertEqual(adjacent_change(s).iloc[2],5.)
        self.assertTrue(pd.isna(adjacent_change(s,['2020-04']).iloc[2]))
        s=pd.Series(np.arange(30,dtype=float),index=pd.period_range('2019-01',periods=30,freq='M'))
        y=year_change(s,['2020-01'])
        self.assertTrue(y.loc['2020'].isna().all())
        self.assertEqual(y.loc['2021-01'],12.)

    def test_actual_lags_preserve_calendar_gaps_and_no_current_price(self):
        d=pd.read_csv(ROOT/'data/processed/monthly_features_target.csv',index_col='month')
        np.testing.assert_allclose(d.price_lag1.iloc[1:],d.wti_price.iloc[:-1],equal_nan=True)
        np.testing.assert_allclose(d.price_change,d.wti_price-d.price_lag1,equal_nan=True)
        np.testing.assert_allclose(d.price_change_lag1.iloc[1:],d.price_change.iloc[:-1],equal_nan=True)
        f=json.loads((ROOT/'results/frozen_specification.json').read_text())
        for s in f['selections']:
            self.assertNotIn('wti_price',s['features']); self.assertNotIn('price_change',s['features'])
            if s['experiment']=='A': self.assertFalse(any(c.startswith('price_') for c in s['features']))

    def test_chronological_splits_and_invalid_targets(self):
        i=pd.period_range('2000-01','2024-12',freq='M')
        d=pd.DataFrame({'wti_price':1.,'price_lag1':1.,'price_change':0.},index=i)
        d.loc['2015-12','wti_price']=np.nan
        train,test=split_year(d,2016,'A')
        self.assertEqual(train.index.max(),pd.Period('2015-11'))
        self.assertEqual(len(test),12)
        self.assertLess(train.index.max(),test.index.min())
        train,test=split_year(d,2023,'B')
        self.assertEqual(train.index.max(),pd.Period('2022-12'))

    def test_training_only_imputation_scaling_and_sparse_screen(self):
        index=pd.period_range('2000-01','2009-12',freq='M')
        train=pd.DataFrame({'x':np.arange(120,dtype=float),'sparse':np.nan,'wti_price':np.arange(120,dtype=float)},index=index)
        train.loc[index[:10],'x']=np.nan
        test=pd.DataFrame({'x':[1e8,np.nan],'sparse':[1.,2.],'wti_price':[999.,999.]},index=pd.period_range('2010-01',periods=2,freq='M'))
        self.assertEqual(eligible_features(train,['x','sparse']),['x'])
        _,model,selected=fit_predict(train,test,['x','sparse'],'A','ridge',{'alpha':10})
        expected=float(np.nanmedian(train.x)); self.assertEqual(model['impute'].statistics_[0],expected)
        self.assertAlmostEqual(model['scale'].mean_[0],float(train.x.fillna(expected).mean()))
        self.assertEqual(selected,['x'])
        with self.assertRaises(ValueError): fit_predict(train,test,['wti_price'],'A','ridge',{'alpha':10})

    def test_final_prices_cannot_change_validation_predictions(self):
        index=pd.period_range('2000-01','2024-12',freq='M')
        d=pd.DataFrame({'x':np.sin(np.arange(len(index))/10),'wti_price':np.arange(len(index))/10,'price_lag1':1.,'price_change':0.},index=index)
        p,_=annual_predictions(d,'A','core',['x'],'ridge',{'alpha':10},[2016,2017],'validation')
        d.loc['2023':,'wti_price']=-1e12; d.loc['2023':,'x']=1e12
        q,_=annual_predictions(d,'A','core',['x'],'ridge',{'alpha':10},[2016,2017],'validation')
        np.testing.assert_array_equal(p.prediction,q.prediction)

    def test_frozen_selection_matches_only_validation_and_final_params(self):
        freeze=json.loads((ROOT/'results/frozen_specification.json').read_text())
        self.assertFalse(freeze['final_tuning_permitted']); self.assertEqual(freeze['selection_cutoff'],'2022-12')
        tuning=pd.read_csv(ROOT/'results/tables/tuning_validation_only.csv')
        folds=json.loads((ROOT/'results/tables/fold_audit.json').read_text())
        for s in freeze['selections']:
            g=tuning[(tuning.experiment==s['experiment'])&(tuning.feature_set==s['feature_set'])&(tuning.family==s['family'])]
            self.assertAlmostEqual(s['validation_mae'],g.mae.min())
            matches=[r for r in folds if r['experiment']==s['experiment'] and r['feature_set']==s['feature_set'] and r['family']==s['family']]
            for r in matches:
                self.assertLess(r['train_end'],r['eval_start'])
                self.assertEqual(r['params'],s['params'])
                if r['phase']=='validation': self.assertLess(r['eval_end'],'2023-01')
        p=pd.read_csv(ROOT/'results/tables/predictions.csv')
        for _,g in p.groupby(['phase','experiment']):
            calendars=[tuple(sorted(h.month)) for _,h in g.groupby('model_id')]
            self.assertEqual(len(set(calendars)),1)

    def test_direction_ties_are_explicit_and_error_is_dollars(self):
        np.testing.assert_array_equal(direction(np.array([-.02,-.01,0.,.01,.02])),[-1,0,0,0,1])
        m=metrics([-1.,2.],[0.,0.],np.array([0.,0.]))
        self.assertEqual(m['mae'],1.5); self.assertEqual(m['direction_accuracy'],0.)

if __name__=='__main__': unittest.main()
