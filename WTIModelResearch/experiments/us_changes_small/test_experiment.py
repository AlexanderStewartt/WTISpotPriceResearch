"""Focused oracle, source, chronology and preservation checks, all read-only."""
import json
import unittest
import numpy as np
import pandas as pd
from features import HERE,ROOT,RAW_NAMES,SA_NAMES,PRICE_HISTORY,dense,adjacent_change,adjust_changes,read_monthly,one_series
from models import fit
from analysis import dependence
from run import protected_inventory,verify_artifacts

class ExperimentChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs=read_monthly(HERE/'inputs.csv')
        cls.verified=read_monthly(ROOT/'data/processed/features/monthly_model_matrix.csv')
        cls.plan=json.loads((HERE/'config.json').read_text())

    def test_adjacent_calendar_signs_no_gap_bridging(self):
        s=pd.Series([100.,108.,97.,101.],index=pd.PeriodIndex(['2000-01','2000-02','2000-04','2000-05'],freq='M'))
        d=adjacent_change(s)
        self.assertEqual(d.loc['2000-02'],8.);self.assertEqual(d.loc['2000-05'],4.)
        self.assertTrue(d.loc['2000-03':'2000-04'].isna().all())
        with self.assertRaises(ValueError):dense(pd.concat([s,s.iloc[:1]]))

    def test_seasonal_is_prior_changes_not_levels_or_future(self):
        index=pd.period_range('1990-01','2002-12',freq='M')
        levels=pd.Series(np.arange(len(index),dtype=float)**2,index=index)
        raw=adjacent_change(levels);adjusted,mean,count=adjust_changes(raw)
        target=pd.Period('2000-06','M');refs=[target-12*k for k in range(1,6)]
        self.assertEqual(count.loc[target],5)
        self.assertEqual(mean.loc[target],raw.loc[refs].mean())
        self.assertEqual(adjusted.loc[target],raw.loc[target]-raw.loc[refs].mean())
        self.assertNotAlmostEqual(mean.loc[target],levels.loc[refs].mean())
        mutated=raw.copy();mutated.loc[target:]=999999.
        _,mutated_mean,_=adjust_changes(mutated)
        pd.testing.assert_series_equal(mean.loc[:target],mutated_mean.loc[:target])
        self.assertTrue(adjusted.loc['1992-06':'1992-12'].isna().all())

    def test_breaks_and_insufficient_compatible_references(self):
        d=self.inputs
        self.assertTrue(pd.isna(d.loc['2005-01',RAW_NAMES[3]]))
        self.assertTrue(pd.isna(d.loc['2021-01',RAW_NAMES[1]]))
        self.assertTrue(pd.isna(d.loc['2008-01',SA_NAMES[3]]))
        self.assertTrue(pd.notna(d.loc['2009-01',SA_NAMES[3]]))
        self.assertTrue(d.loc['2021-01':'2023-12',SA_NAMES[1]].isna().all())
        self.assertTrue(pd.isna(d.loc['2024-01',SA_NAMES[1]]))
        self.assertTrue(pd.notna(d.loc['2024-02',SA_NAMES[1]]))
        self.assertTrue(pd.notna(d.loc['2025-01',SA_NAMES[1]]))
        self.assertTrue(pd.isna(d.loc['2000-01',RAW_NAMES[0]]))
        context=read_monthly(HERE/'seasonal_reference_audit.csv')
        self.assertEqual(context.loc['2024-02',RAW_NAMES[1]+'_prior_count'],3)
        refs=d.loc[['2021-02','2022-02','2023-02'],RAW_NAMES[1]].mean()
        self.assertAlmostEqual(d.loc['2024-02',SA_NAMES[1]],d.loc['2024-02',RAW_NAMES[1]]-refs)

    def test_sources_units_and_native_stock_conversion(self):
        d=self.inputs
        for sid,col,name in [('MCESTUS1','canonical_crude_stock_raw',RAW_NAMES[3]),('MGTSTUS1','gasoline_stock_raw',RAW_NAMES[4]),('MDISTUS1','distillate_stock_raw',RAW_NAMES[5])]:
            native=pd.read_excel(ROOT/f'data/raw/external_signals/{sid}.xls',sheet_name=1,header=2)
            self.assertIn('Thousand Barrels',native.columns[1])
            levels=pd.Series(pd.to_numeric(native.iloc[:,1]).to_numpy()/1000,index=pd.PeriodIndex(pd.to_datetime(native.iloc[:,0]),freq='M'))
            expected=adjacent_change(levels).reindex(d.index).loc['2005-02':]
            np.testing.assert_allclose(d.loc[expected.index,name],expected,equal_nan=True,atol=1e-10)
        supply=pd.read_csv(ROOT/'data/snapshots/supply.csv');s=supply[supply.country_id=='USA']
        self.assertEqual(set(s.unit),{'million_barrels_per_day'})
        expected=adjacent_change(pd.Series(s.production_mbd.to_numpy(),index=pd.PeriodIndex(s.period,freq='M'))).reindex(d.index)
        np.testing.assert_allclose(d[RAW_NAMES[0]],expected,equal_nan=True)
        for path,key,alias,period,num,unitcol,unit,name in [
            ('demand_us.csv','measurement','total_petroleum','period','standardized_value','standardized_unit','million_barrels/day',RAW_NAMES[1]),
            ('refinery.csv','measurement_id','crude_inputs_refiner_blender','observation_period','standardized_value','standardized_units','million barrels/day',RAW_NAMES[2])]:
            source=pd.read_csv(ROOT/'data/snapshots'/path)
            levels=one_series(source,key,alias,period,num,unitcol,unit)
            expected=adjacent_change(levels,['2021-01'] if name==RAW_NAMES[1] else []).reindex(d.index)
            np.testing.assert_allclose(d[name],expected,equal_nan=True)
            with self.assertRaises(ValueError):one_series(source,key,alias,period,num,unitcol,'wrong unit')

    def test_weekly_approximation_measurement_dates_and_units(self):
        inv=pd.read_csv(ROOT/'data/snapshots/inventory_us.csv');inv=inv[inv.series_id=='WCESTUS1'].copy()
        inv['date']=pd.to_datetime(inv.observation_period);inv['month']=inv.date.dt.to_period('M')
        selected=inv.sort_values('date').groupby('month').tail(1).set_index('month')
        context=read_monthly(ROOT/'data/processed/features/all_source_context_and_features.csv')
        early=pd.period_range('1999-12','2004-12',freq='M')
        np.testing.assert_allclose(selected.loc[early,'inventory_million_barrels'],context.loc[early,'canonical_crude_stock_raw'])
        np.testing.assert_allclose(selected.loc[early,'original_value']/1000,selected.loc[early,'inventory_million_barrels'])
        flags=read_monthly(HERE/'inventory_quality_flags.csv').loc[:'2004-12']
        dates=pd.to_datetime(flags.crude_stock_measurement_date)
        self.assertTrue((pd.PeriodIndex(dates,freq='M')==flags.index).all())
        np.testing.assert_array_equal(flags.crude_stock_age_days,(flags.index.to_timestamp(how='end').normalize()-pd.DatetimeIndex(dates)).days)

    def test_official_target_and_history_alignment(self):
        native=pd.read_excel(ROOT/'data/raw/WTI_spot_monthly.xls',sheet_name=1,header=2)
        prices=pd.Series(native.iloc[:,1].to_numpy(dtype=float),index=pd.PeriodIndex(pd.to_datetime(native.iloc[:,0]),freq='M'))
        d=self.inputs
        for col,expected in [('wti_price',prices),('price_lag1',prices.shift(1)),('price_change',prices.diff()),('price_change_lag1',prices.diff().shift(1)),('price_change_lag2',prices.diff().shift(2))]:
            np.testing.assert_allclose(d[col],expected.reindex(d.index),atol=1e-10)
        # Synthetic negative prices remain valid under dollar-change reconstruction.
        p=pd.Series([20.,-5.,10.]);delta=p.diff();np.testing.assert_allclose(p.iloc[1:],p.shift(1).iloc[1:]+delta.iloc[1:])

    def test_primary_secondary_manifests_no_current_target(self):
        variants=self.plan['variants']
        for v,expected in [('raw',RAW_NAMES),('adjusted',SA_NAMES),('both',RAW_NAMES+SA_NAMES)]:
            self.assertEqual(variants[v],expected);self.assertEqual(variants[v+'_history'],expected+PRICE_HISTORY)
            self.assertFalse(any(c.startswith('price_') or c=='wti_price' for c in variants[v]))
        manifest=pd.read_csv(ROOT/'results/tables/feature_manifest.csv')
        self.assertEqual(variants['original_core'],manifest[manifest.feature_set=='core'].feature.tolist()+PRICE_HISTORY)

    def test_training_only_preprocessing_and_target_exclusion(self):
        train=self.inputs.loc[:'2015-12'].copy();test=self.inputs.loc['2016-01':'2016-12'].copy()
        cols=RAW_NAMES;params=self.plan['frozen_parameters']['core']['ridge']
        _,_,a,selected=fit(train,test,cols,'ridge',params,self.plan)
        extreme=test.copy();extreme[cols]=1e9;extreme.wti_price=-1e9;extreme.price_change=1e9
        _,_,b,selected_b=fit(train,extreme,cols,'ridge',params,self.plan)
        self.assertEqual(selected,selected_b)
        for step,attrs in [('impute',['statistics_']),('scale',['mean_','scale_']),('model',['coef_','intercept_'])]:
            for attr in attrs:np.testing.assert_array_equal(getattr(a.named_steps[step],attr),getattr(b.named_steps[step],attr))
        with self.assertRaises(ValueError):fit(train,test,['wti_price'],'ridge',params,self.plan)
        with self.assertRaises(ValueError):fit(train,test,['price_change'],'ridge',params,self.plan)
        with self.assertRaises(ValueError):fit(test,train,cols,'ridge',params,self.plan)

    def test_refit_runs_neutral_and_missing_calendar_policy(self):
        g=pd.DataFrame(dict(month=['2020-11','2020-12','2021-01','2021-02','2021-04','2021-05'],signed_error=[2.,3.,4.,.005,5.,6.]))
        dep,runs=dependence(g)
        self.assertEqual(dep['lag1_pairs'],3);self.assertEqual(dep['lag1_cross_refit_pairs'],4)
        self.assertEqual([r['length'] for r in runs],[2,1,2])
        self.assertEqual(dep['longest_underprediction_run'],2)

    def test_saved_paired_calendars_artifacts_and_reconstruction(self):
        p=pd.read_csv(HERE/'predictions.csv')
        result=verify_artifacts(self.inputs,self.verified,p)
        self.assertEqual(result['reloaded_models'],176)
        self.assertTrue(result['paired_calendars_identical'])

    def test_preexisting_files_preserved(self):
        self.assertEqual(json.loads((HERE/'preservation_before.json').read_text()),protected_inventory())

if __name__=='__main__':unittest.main()
