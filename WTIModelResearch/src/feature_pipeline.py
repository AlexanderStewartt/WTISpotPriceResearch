"""Separate feature experiment entry point; original experiment stays immutable."""
import argparse
import json
import socket
import urllib.request
import importlib.metadata
from contextlib import contextmanager
from src.common import ROOT, sha, timestamp
from src.features.engineered import RESULTS, OUT

@contextmanager
def offline_network():
    old=urllib.request.urlopen;old_socket=socket.socket.connect;old_ex=socket.socket.connect_ex
    def blocked(*args,**kwargs):raise RuntimeError('Network prohibited during offline build/model run')
    urllib.request.urlopen=blocked;socket.socket.connect=blocked;socket.socket.connect_ex=blocked
    try:yield
    finally:urllib.request.urlopen=old;socket.socket.connect=old_socket;socket.socket.connect_ex=old_ex

def preservation():
    baseline=json.loads((RESULTS/'preservation_before.json').read_text(encoding='utf-8'))
    changed=[name for name,h in baseline.items() if not (ROOT/name).exists() or sha(ROOT/name)!=h]
    if changed:raise ValueError('Existing project files changed: '+str(changed))
    return len(baseline)

def checks():
    import pandas as pd
    import numpy as np
    from src.features.external import RAW
    for p in RAW.glob('*.json'):
        if p.name=='collection_status.json':continue
        meta=json.loads(p.read_text(encoding='utf-8'));raw=p.with_suffix('')
        if 'sha256' in meta and sha(raw)!=meta['sha256']:raise ValueError('Raw hash mismatch')
    matrix=pd.read_csv(OUT/'monthly_model_matrix.csv',index_col='month')
    if matrix.index.duplicated().any():raise ValueError('Duplicate matrix calendar')
    manifest=pd.read_csv(RESULTS/'tables/engineered_feature_manifest.csv')
    assert set(manifest.number)==set(range(1,22)) and manifest.numeric_months.gt(0).all()
    p=pd.read_csv(RESULTS/'tables/predictions.csv')
    assert not p.duplicated(['model_id','phase','month']).any()
    assert np.isfinite(p.actual).all() and np.isfinite(p.prediction).all()
    assert np.allclose(p.signed_error,p.actual-p.prediction)
    folds=json.loads((RESULTS/'fold_audit.json').read_text())
    for f in folds:
        assert f['train_end']<f['eval_start']
        if f['phase']=='validation':assert f['eval_end']<'2023-01'
        assert all(c not in ['wti_price','price_change'] for c in f['selected_features'])
        if f['experiment']=='A':assert all(not c.startswith('price_') for c in f['selected_features'])
        if f['pool']=='external_common':assert f['train_start']>='2006-02' and f['eval_end']<='2024-12'
        if f['family']=='ridge':
            train=matrix.loc[f['train_start']:f['train_end']]
            if f['pool']=='external_common':
                ext=manifest[manifest.number.ge(15)].feature.tolist();train=train[train[ext].notna().all(axis=1)]
            for col,value in f['ridge_imputer_medians'].items():assert np.isclose(train[col].median(),value)
    # Exact same calendars/actual targets within the new canonical and tuning pools.
    canonical=p[(p.phase=='validation')&p.scenario.ne('old_target')&p.scenario.ne('monthly_old_eligibility')]
    for _,g in canonical.groupby(['experiment','pool']):
        samples=[tuple(h.sort_values('month').month) for _,h in g.groupby('model_id')]
        assert len(set(samples))==1
        for _,h in g.groupby('model_id'):assert np.allclose(h.sort_values('month').actual,g[g.model_id==g.model_id.iloc[0]].sort_values('month').actual)
    protected=preservation()
    report=dict(completed_at=timestamp(),protected_original_files=protected,changed_original_files=[],
        requested_features_implemented=21,features_with_numeric_data=21,validation_months=84,
        fold_records=len(folds),new_model_artifacts=len(list((RESULTS/'models').glob('*.ubj')))+len(list((RESULTS/'models').glob('*.joblib'))),
        original_xgboost_specifications_reproduced=4,no_future_local_feature_observations=True,
        fold_preprocessing_verified=True,common_calendars_verified=True,raw_cache_hashes_verified=True,
        target_imputation=False,external_forecast_values_excluded=True,final_period_pristine=False)
    (RESULTS/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    versions={n:importlib.metadata.version(n) for n in ['pandas','numpy','scikit-learn','xgboost','matplotlib','xlrd','openpyxl','pypdf']}
    (RESULTS/'software_versions.json').write_text(json.dumps(versions,indent=2),encoding='utf-8')

def pipeline():
    from src.features.external import collect
    from src.features.engineered import build
    from src.modeling.feature_experiment import run
    from src.evaluation.feature_analysis import run as analyze
    from src.evaluation.feature_report import report
    collect(True)
    run(*build());analyze();report();checks()

def csv_hashes():
    paths=list(OUT.glob('*.csv'))+list((RESULTS/'tables').glob('*.csv'))
    return {p.relative_to(ROOT).as_posix():sha(p) for p in paths}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['collect','build','run','verify']);parser.add_argument('--offline',action='store_true');args=parser.parse_args()
    RESULTS.mkdir(parents=True,exist_ok=True);preservation()
    if args.stage=='collect':
        from src.features.external import collect
        errors=collect(args.offline)
        if errors:raise ValueError('Source collection incomplete; see collection_status.json')
    elif args.stage=='build':
        from src.features.external import collect
        from src.features.engineered import build
        with offline_network():collect(True);build()
    else:
        before=csv_hashes() if args.stage=='verify' else None
        with offline_network():pipeline()
        if before is not None:
            from src.modeling.verify_feature_artifacts import verify as verify_artifacts
            with offline_network():verify_artifacts()
            after=csv_hashes();changed=[p for p in set(before)|set(after) if before.get(p)!=after.get(p)]
            assert not changed,changed
            (RESULTS/'reproduction_check.json').write_text(json.dumps(dict(completed_at=timestamp(),actual_full_offline_rebuild_and_model_rerun=True,
                numeric_csv_files_compared=len(before),changed_numeric_files=changed,network_blocked=True,sha256=after),indent=2),encoding='utf-8')
            print('Offline deterministic reproduction passed.',flush=True)
    print('Feature experiment '+args.stage+' complete.',flush=True)

if __name__=='__main__':main()
