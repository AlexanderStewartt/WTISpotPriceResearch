import json
import importlib.metadata
import platform
from pathlib import Path
import pandas as pd
from src.common import ROOT,sha,timestamp

OUT=ROOT/'results/diagnostics'
def write_json(name,value):
    (OUT/name).write_text(json.dumps(value,indent=2,ensure_ascii=False,default=str),encoding='utf-8')
def csv(name,frame):
    frame.to_csv(OUT/'tables'/name,index=False)
def originals():
    paths=[]
    for folder in ['config','data','results/models','results/tables','results/charts']:
        paths.extend(p for p in (ROOT/folder).rglob('*') if p.is_file())
    paths.extend(p for p in (ROOT/'results').glob('*') if p.is_file())
    paths.extend(p for p in (ROOT/'notes').glob('*') if p.is_file() and p.name!='model_diagnostics.md')
    paths += [ROOT/'AGENTS.md',ROOT/'README.md',ROOT/'requirements.txt',ROOT/'requirements-lock.txt']
    return {str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in sorted(set(paths))}

def load():
    frozen=json.loads((ROOT/'results/frozen_specification.json').read_text(encoding='utf-8'))
    predictions=pd.read_csv(ROOT/'results/tables/predictions.csv')
    predictions['signed_error']=predictions.actual-predictions.prediction
    predictions['absolute_error']=predictions.signed_error.abs()
    data=pd.read_csv(ROOT/'data/processed/monthly_features_target.csv',index_col='month')
    data.index=pd.PeriodIndex(data.index,freq='M')
    features=pd.read_csv(ROOT/'results/tables/feature_manifest.csv')
    folds=json.loads((ROOT/'results/tables/fold_audit.json').read_text())
    return frozen,predictions,data,features,folds

def predefine(frozen):
    plan=dict(label='HINDSIGHT / ORACLE diagnostic audit; validation 2016–2022 only for development',recorded_before_fitting_at=timestamp(),
              original_frozen_sha256=sha(ROOT/'results/frozen_specification.json'),seed=1729,validation_years=list(range(2016,2023)),
              error_sign='actual minus predicted; positive underprediction',baseline_difference_sign='model absolute error minus baseline absolute error; positive model worse',
              group_removal_sign='removed-group error minus full-model error; positive removal worse',
              price_bin_edges=[40,70],price_bin_convention='fixed: <=40, (40,70], >70 dollars/barrel',change_bin_edges=[-5,-.01,.01,5],
              change_bin_convention='fixed: <=-5, (-5,-.01), ties abs(change)<=.01, (.01,5), >=5 dollars/barrel',
              win_tie_tolerance_dollars=.01,direction_tie_tolerance_dollars=.01,rolling_window_calendar_months=6,error_lags=list(range(1,7)),
              run_policy='reset at missing calendar month, January model refit, or neutral error <=.01; no joining across years',
              lag_policy='Pearson error(t),error(t-lag), exact calendar pairs; primary within same refit year, pooled-boundary version sensitivity; descriptive, no formal significance tests',
              lead_lag_offsets=[-2,-1,0,1,2],lead_lag_policy='descriptive predicted(t) versus actual(t+offset), exact calendar pairs within same refit year; no shifted MAE or improvement claim',
              worst_months_per_experiment=10,worst_ranking='maximum absolute validation error across core XGBoost/Ridge; unique months, A and B separately; joint data inspection deduplicates overlap',
              novelty='training median/scaling only; RMS standardized Euclidean nearest-neighbor distance; percentile relative to training leave-one-out nearest distances',
              learning_curve=dict(feature_set='core',families=['xgb','ridge'],experiments=['A','B'],training_calendar_months=[120,180,'expanding'],evaluation_years=list(range(2018,2023)),
                                  settings='original selected parameters; common 60 validation months; training-only coverage/imputation/scaling refitted'),
              group_protocol='original fixed-setting expanded XGBoost group removals; reuse saved MAE and reconstruct missing RMSE/yearly/prediction detail; also combined international removal',
              no_final_candidate_evaluation=True,no_early_stopping=True,no_new_datasets=True,complexity_specs=[])
    for s in frozen['selections']:
        if s['family']!='xgb' or s['feature_set']=='price_only': continue
        base=s['params']
        less={**base,'max_depth':base['max_depth']+1,'min_child_weight':12,'reg_lambda':15,'reg_alpha':1,'n_estimators':300}
        simpler={**base,'max_depth':1,'min_child_weight':36,'reg_lambda':50,'reg_alpha':4,'n_estimators':180}
        plan['complexity_specs'].append(dict(experiment=s['experiment'],feature_set=s['feature_set'],features=s['features'],candidates={'existing':base,'less_restrictive':less,'simpler':simpler},
                                            learning_rate=.03,subsample=1.,colsample_bytree=1.,tree_method='hist',n_jobs=2))
    return plan

def versions():
    return dict(python=platform.python_version(),packages={p:importlib.metadata.version(p) for p in ['numpy','pandas','scipy','scikit-learn','xgboost','matplotlib','joblib']})
