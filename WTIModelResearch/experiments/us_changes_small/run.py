"""Offline entry point; every write is inside this experiment directory."""
import argparse
import hashlib
import importlib.metadata
import json
import socket
import urllib.request
import joblib
import numpy as np
import pandas as pd
from xgboost import XGBRegressor
from features import HERE,ROOT,RAW_NAMES,SA_NAMES,read_monthly,build
from models import configuration,run
from analysis import analyze,charts,report

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def protected_inventory():
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(ROOT.rglob('*'))
        if p.is_file() and not any(s in ['.venv','.git','__pycache__'] for s in p.relative_to(ROOT).parts)
        and HERE not in p.parents}

def preservation():
    before=json.loads((HERE/'preservation_before.json').read_text())
    after=protected_inventory()
    if before!=after:
        changed=[p for p in before if before[p]!=after.get(p)]
        added=[p for p in after if p not in before]
        raise AssertionError(f'Protected files changed: {changed}; added: {added}')
    (HERE/'preservation_after.json').write_text(json.dumps(after,indent=2),encoding='utf-8')
    return len(before)

def verify_artifacts(inputs,verified,p):
    folds=json.loads((HERE/'fold_audit.json').read_text());data=verified.copy()
    for c in RAW_NAMES+SA_NAMES:data[c]=inputs[c]
    max_reload=0.;calendars={};retained={};unavailable=[]
    for a in folds:
        key=(a['phase'],a['year']);calendar=(a['train_months'],a['eval_months'])
        if key in calendars:assert calendars[key]==calendar
        calendars[key]=calendar
        train=data.loc[pd.PeriodIndex(a['train_months'],freq='M')];test=data.loc[pd.PeriodIndex(a['eval_months'],freq='M')]
        assert train.index.max()<test.index.min()
        cols=a['selected_features'];assert not {'wti_price','price_change'}.intersection(cols)
        if a['variant'] in ['raw','adjusted','both']:assert not any(c.startswith('price_') for c in cols)
        stem=HERE/'models'/f"{a['phase']}_{a['variant']}_{a['family']}_{a['year']}"
        if a['family']=='xgb':model=XGBRegressor();model.load_model(str(stem)+'.ubj')
        else:
            model=joblib.load(str(stem)+'.joblib')
            np.testing.assert_allclose(model.named_steps['impute'].statistics_,train[cols].median())
            transformed=model.named_steps['impute'].transform(train[cols])
            np.testing.assert_allclose(model.named_steps['scale'].mean_,transformed.mean(axis=0))
            np.testing.assert_allclose(model.named_steps['scale'].var_,transformed.var(axis=0))
        expected=p[(p.phase==a['phase'])&(p.variant==a['variant'])&(p.family==a['family'])&(p.year==a['year'])].sort_values('month')
        np.testing.assert_array_equal(expected.month.to_numpy(),test.index.astype(str).to_numpy())
        delta=model.predict(test[cols]);difference=float(np.max(abs(delta-expected.predicted_change)))
        max_reload=max(max_reload,difference);np.testing.assert_allclose(delta,expected.predicted_change,atol=1e-10,rtol=1e-10)
        np.testing.assert_allclose(expected.prediction,expected.previous_price+delta,atol=1e-10)
        retained.setdefault(a['variant'],[]).append(len(cols))
        if a['entirely_unavailable_training']:unavailable.append(dict(phase=a['phase'],variant=a['variant'],family=a['family'],year=a['year'],features=a['entirely_unavailable_training']))
    original=pd.read_csv(ROOT/'results/feature_experiments/tables/predictions.csv');control_checks={}
    for family in ['xgb','ridge','baseline']:
        for variant,role in [('original_core','original'),('price_only','price_only'),('persistence','persistence')]:
            if (family=='baseline')!=(variant=='persistence'):continue
            mid=f'B_canonical_full_{role}_{family}' if variant!='persistence' else 'B_canonical_full_persistence'
            prev=original[(original.model_id==mid)&(original.phase=='validation')].sort_values('month')
            current=p[(p.family==family)&(p.variant==variant)&(p.phase=='validation')].sort_values('month')
            assert len(prev)==len(current)==84,mid
            np.testing.assert_array_equal(prev.month.to_numpy(),current.month.to_numpy())
            np.testing.assert_allclose(prev.actual,current.actual_price,rtol=0,atol=1e-10)
            np.testing.assert_allclose(prev.prediction,current.prediction,rtol=0,atol=1e-8)
            control_checks[mid]=float(np.max(abs(prev.prediction.to_numpy()-current.prediction.to_numpy())))
    for phase,n in [('validation',84),('exploratory',42)]:
        groups=p[p.phase==phase].groupby(['family','variant']);assert len(groups)==17
        for _,g in groups:
            assert len(g)==n and g.month.nunique()==n
            np.testing.assert_allclose(g.actual_price-g.previous_price,g.actual_change,atol=1e-10)
            np.testing.assert_allclose(g.prediction-g.previous_price,g.predicted_change,atol=1e-10)
            np.testing.assert_allclose(g.actual_price-g.prediction,g.signed_error,atol=1e-10)
    recorded=pd.read_csv(HERE/'validation_predictions_before_exploratory.csv')
    pd.testing.assert_frame_equal(recorded,p[p.phase=='validation'].reset_index(drop=True),check_exact=False,atol=1e-10,rtol=1e-10)
    return dict(reloaded_models=len(folds),reload_max_absolute_difference=max_reload,paired_calendars_identical=True,
        controls_reproduced_max_prediction_differences=control_checks,
        retained_feature_count_ranges={v:[min(counts),max(counts)] for v,counts in retained.items()},entirely_unavailable_training_features=unavailable,
        valid_target_months=318,validation_months=84,exploratory_months=42,initial_train_months=192,
        no_predictor_complete_case_deletions=True,training_preprocessing_verified=True,reconstruction_verified=True,
        validation_record_unchanged_by_exploratory=True)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--offline',action='store_true',required=True);parser.add_argument('--verify',action='store_true');args=parser.parse_args()
    def forbidden(*args,**kwargs):raise RuntimeError('Network disabled in this isolated offline experiment')
    urllib.request.urlopen=forbidden;socket.socket.connect=forbidden;socket.create_connection=forbidden
    prior_csv={p.name:sha(p) for p in HERE.glob('*.csv')} if args.verify else {}
    if args.verify and not prior_csv:raise ValueError('Run once before --verify')
    protected=preservation()
    files=['data/processed/features/monthly_model_matrix.csv','data/processed/features/all_source_context_and_features.csv','data/processed/features/feature_quality_flags.csv',
        'data/snapshots/supply.csv','data/snapshots/demand_us.csv','data/snapshots/refinery.csv','data/snapshots/inventory_us.csv',
        'data/raw/WTI_spot_monthly.xls','data/raw/external_signals/MCESTUS1.xls','data/raw/external_signals/MGTSTUS1.xls','data/raw/external_signals/MDISTUS1.xls',
        'results/frozen_specification.json','results/tables/feature_manifest.csv','config/features.yaml','config/experiment.yaml','results/feature_experiments/tables/predictions.csv']
    provenance=dict(input_sha256={f:sha(ROOT/f) for f in files},dependency_versions={n:importlib.metadata.version(n) for n in ['numpy','pandas','scikit-learn','xgboost','matplotlib','joblib','xlrd']},offline=True)
    (HERE/'provenance.json').write_text(json.dumps(provenance,indent=2),encoding='utf-8')
    plan=configuration();inputs,verified=build();predictions,selection=run(inputs,verified,plan)
    metrics=analyze(predictions);charts(predictions,metrics,selection)
    checks=verify_artifacts(inputs,verified,predictions);checks['unchanged_preexisting_project_files']=preservation()
    if (HERE/'focused_tests.json').exists():checks['focused_tests']=json.loads((HERE/'focused_tests.json').read_text())
    checks['deterministic_csv_rerun_verified']=bool(args.verify)
    if args.verify:
        after_csv={p.name:sha(p) for p in HERE.glob('*.csv')}
        assert prior_csv==after_csv,'CSV reproducibility check failed'
        checks['matching_deterministic_csv_count']=len(after_csv)
    (HERE/'verification.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    report(metrics,selection,checks)
    (HERE/'README.md').write_text('''# Isolated U.S. monthly changes experiment B

Run from `C:\\Users\\admin\\Desktop\\WTIModelResearch` using existing dependencies and cached datasets:

```powershell
.\\.venv\\Scripts\\python.exe -B experiments/us_changes_small/run.py --offline
.\\.venv\\Scripts\\python.exe -B -m unittest discover -s experiments/us_changes_small -p "test_*.py" -v
.\\.venv\\Scripts\\python.exe -B experiments/us_changes_small/run.py --offline --verify
```

All writes stay in this directory. No collection or dependency installation. `--verify` performs another full offline run, checks deterministic CSV hashes, reloads all models, reproduces corrected-target validation controls and checks all pre-existing project hashes. Python `-B` prevents cache writes outside this directory.

Read [report.md](report.md) for the six answers and complete results. Primary models contain exactly six raw differences, six seasonal residuals, or both twelve; secondary models add exactly three frozen B price-history inputs. Settings and source paths/hashes are recorded in config.json, feature_manifest.json and provenance.json. Sources and original controls are read without modification.

inputs.csv is the single compact model input table; quality flags and historical-reference audit are separate. predictions.csv, metrics.csv, comparisons.csv, paired_monthly_differences.csv and signed_error_runs.csv retain every configuration, phase and month. fold_audit.json records identical calendars, missingness, selected features and training preprocessing. Model artifacts are in models/; four figures are in charts/.

validation_predictions_before_exploratory.csv and validation_selection.json record development results before exploratory evaluation. All six predefined compact configurations per family and both trained controls are evaluated in both periods; selections affect only charts. This hindsight/oracle experiment reuses previously inspected history and cannot provide independent confirmation.
''',encoding='utf-8')
    print(json.dumps(checks,indent=2),flush=True)

if __name__=='__main__':main()
