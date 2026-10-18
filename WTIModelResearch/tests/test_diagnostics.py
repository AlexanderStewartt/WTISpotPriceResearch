import json
import unittest
import numpy as np
import pandas as pd
from src.common import ROOT
from src.diagnostics.calculations import measures,pair_baseline,error_runs,lag_pairs,rolling_errors,compression
from src.diagnostics.fitting import evaluate

class DiagnosticCalculations(unittest.TestCase):
    def test_error_sign_and_paired_absolute_errors(self):
        a=pd.DataFrame({'month':['2020-02','2020-01','2020-03'],'actual':[5.,0.,4.],'prediction':[3.,2.,4.]})
        b=pd.DataFrame({'month':['2020-01','2020-02','2020-03'],'actual':[0.,5.,4.],'prediction':[1.,0.,4.005]})
        p=pair_baseline(a,b,.01)
        self.assertEqual(p.outcome.tolist(),['loss','win','tie'])
        np.testing.assert_allclose(p.absolute_error_difference,[1.,-3.,-.005])
        np.testing.assert_allclose(p.cumulative_difference,[1.,-2.,-2.005])
        m=measures([5.,0.],[3.,2.]);self.assertEqual(m['bias'],0.);self.assertEqual(m['mae'],2.)
        with self.assertRaises(ValueError):pair_baseline(a,b.iloc[:2])
        b.loc[0,'actual']=100.
        with self.assertRaises(ValueError):pair_baseline(a,b)

    def test_runs_reset_at_calendar_gaps_refits_and_ties(self):
        d=pd.DataFrame({'month':['2019-11','2019-12','2020-01','2020-03','2020-04','2020-05'],'year':[2019,2019,2020,2020,2020,2020],'signed_error':[2.,2.,2.,2.,0.,-3.]})
        r=error_runs(d)
        self.assertEqual(r.n.tolist(),[2,1,1,1])
        self.assertEqual(r.direction.iloc[-1],'overprediction')
        self.assertEqual(r.start.tolist(),['2019-11','2020-01','2020-03','2020-05'])

    def test_acf_exact_calendar_pairs_and_boundary_sensitivity(self):
        d=pd.DataFrame({'month':['2019-11','2019-12','2020-01','2020-03','2020-04'],'year':[2019,2019,2020,2020,2020],'signed_error':[1.,2.,3.,4.,5.]})
        a=lag_pairs(d,2)
        self.assertEqual(a[(a.boundary_policy=='within_refit_year')&(a.lag==1)].n_pairs.iloc[0],2)
        self.assertEqual(a[(a.boundary_policy=='including_refit_boundaries')&(a.lag==1)].n_pairs.iloc[0],3)
        # Missing February must not make January and March adjacent.
        self.assertEqual(a[(a.boundary_policy=='within_refit_year')&(a.lag==2)].n_pairs.iloc[0],1)

    def test_trailing_error_does_not_skip_calendar_holes(self):
        d=pd.DataFrame({'month':['2020-01','2020-02','2020-04','2020-05'],'signed_error':[1.,2.,4.,5.]})
        r=rolling_errors(d,3)
        self.assertTrue(r.trailing_bias.isna().all())
        self.assertEqual(r.loc[r.month.eq('2020-04'),'window_numeric_months'].iloc[0],2)

    def test_compression_slope_orientation_and_negative_prices(self):
        r=compression([-10.,0.,10.],[-5.,0.,5.])
        self.assertAlmostEqual(r['predicted_on_actual_slope'],.5)
        self.assertAlmostEqual(r['std_ratio'],.5);self.assertAlmostEqual(r['range_ratio'],.5)
        self.assertEqual(r['predicted_min'],-5.)

    def test_new_fits_reject_final_data_before_any_fitting(self):
        d=pd.DataFrame(index=pd.period_range('2000-01','2023-01',freq='M'))
        with self.assertRaisesRegex(ValueError,'final-test'):evaluate(d,{},[2016])

    def test_saved_diagnostic_folds_never_use_evaluation_or_final_months(self):
        out=ROOT/'results/diagnostics'
        a=json.loads((out/'diagnostic_fold_audit.json').read_text())
        plan=json.loads((out/'diagnostic_config.json').read_text())
        self.assertTrue(plan['no_final_candidate_evaluation'])
        self.assertTrue(plan['no_early_stopping'])
        for f in a:
            self.assertLess(f['train_end'],f['eval_start']);self.assertLess(f['eval_end'],'2023-01')
            self.assertFalse(set(f['features']) & {'wti_price','price_change'})
        gp=pd.read_csv(out/'tables/group_removal_predictions.csv')
        for _,g in gp.groupby('experiment'):
            calendars={tuple(sorted(h.month)) for _,h in g.groupby('removed_group')}
            self.assertEqual(len(calendars),1);self.assertEqual(len(next(iter(calendars))),84)
        c=pd.read_csv(out/'tables/complexity_predictions.csv')
        for _,g in c.groupby(['experiment','feature_set']):
            self.assertEqual(len({tuple(sorted(h.month)) for _,h in g.groupby('variant')}),1)

if __name__=='__main__':unittest.main()
