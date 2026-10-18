"""Yearly walk-forward selection, pre-test freeze, then annual final evaluation."""
import json
import joblib
import numpy as np
import pandas as pd
from src.common import ROOT, config, timestamp, sha, write_json
from src.modeling.models import fit_predict
from src.evaluation.metrics import metrics

def split_year(data,year,experiment):
    # Calendar gaps are preserved in the feature table; only training/evaluation targets filter rows.
    required=['wti_price'] if experiment=='A' else ['wti_price','price_lag1','price_change']
    valid=data[required].notna().all(axis=1)
    train=data[(data.index.year<year)&valid]
    test=data[(data.index.year==year)&valid]
    if not train.empty and not test.empty and train.index.max()>=test.index.min(): raise ValueError('Split overlap')
    return train,test

def annual_predictions(data,experiment,feature_set,features,family,params,years,phase,save_models=False):
    rows=[]; audit=[]
    for year in years:
        train,test=split_year(data,year,experiment)
        if test.empty: continue
        pred,model,selected=fit_predict(train,test,features,experiment,family,params)
        name=f'{experiment}_{feature_set}_{family}'
        for month,p in zip(test.index,pred):
            rows.append(dict(month=str(month),year=year,phase=phase,experiment=experiment,feature_set=feature_set,model=family,model_id=name,
                             actual=float(test.loc[month,'wti_price']),prediction=float(p),previous_price=float(test.loc[month,'price_lag1']),
                             actual_change=float(test.loc[month,'price_change']),predicted_change=float(p-test.loc[month,'price_lag1']),
                             train_start=str(train.index.min()),train_end=str(train.index.max()),train_n=len(train),feature_n=len(selected)))
        audit.append(dict(phase=phase,experiment=experiment,feature_set=feature_set,family=family,year=year,
                          train_start=str(train.index.min()),train_end=str(train.index.max()),train_n=len(train),eval_start=str(test.index.min()),eval_end=str(test.index.max()),eval_n=len(test),
                          selected_features=selected,dropped_candidates=[c for c in features if c not in selected],params=params))
        if save_models:
            stem=f'results/models/{name}_{year}'
            if family=='xgb': model.save_model(ROOT/(stem+'.ubj'))
            else: joblib.dump(model,ROOT/(stem+'.joblib'))
            write_json(stem+'.json',audit[-1])
    return pd.DataFrame(rows),audit

def baselines(data,years,phase):
    rows=[]
    for ex in ['A','B']:
        for year in years:
            train,test=split_year(data,year,ex)
            if test.empty: continue
            names=['training_mean','persistence'] if ex=='A' else ['persistence']
            for family in names:
                for month,r in test.iterrows():
                    p=float(train.wti_price.mean()) if family=='training_mean' else float(r.price_lag1)
                    if not np.isfinite(p): continue
                    rows.append(dict(month=str(month),year=year,phase=phase,experiment=ex,feature_set='baseline',model=family,model_id=f'{ex}_baseline_{family}',actual=r.wti_price,prediction=p,previous_price=r.price_lag1,actual_change=r.price_change,predicted_change=p-r.price_lag1,train_start=str(train.index.min()),train_end=str(train.index.max()),train_n=len(train),feature_n=0))
    return pd.DataFrame(rows)

def summarize(predictions):
    rows=[]
    for keys,g in predictions.groupby(['phase','experiment','feature_set','model','model_id']):
        row=dict(zip(['phase','experiment','feature_set','model','model_id'],keys))
        row.update(metrics(g.actual,g.prediction,g.previous_price.to_numpy() if row['experiment']=='B' else None))
        row.update(start=g.month.min(),end=g.month.max(),period='pooled')
        rows.append(row)
        for year,h in g.groupby('year'):
            a=row.copy(); a.update(metrics(h.actual,h.prediction,h.previous_price.to_numpy() if row['experiment']=='B' else None)); a.update(start=h.month.min(),end=h.month.max(),period=str(year)); rows.append(a)
    out=pd.DataFrame(rows)
    for baseline in ['persistence','training_mean']:
        lookup=out[out.model.eq(baseline)].set_index(['phase','experiment','period']).mae
        out['mae_improvement_vs_'+baseline]=[lookup.get((r.phase,r.experiment,r.period),np.nan)-r.mae for r in out.itertuples()]
    for family in ['xgb','ridge']:
        lookup=out[out.feature_set.eq('price_only')&out.model.eq(family)].set_index(['phase','experiment','period']).mae
        out['mae_improvement_vs_price_only_'+family]=[lookup.get((r.phase,r.experiment,r.period),np.nan)-r.mae for r in out.itertuples()]
    return out

def run(data,core,expanded,manifest):
    e=config('experiment'); valyears=e['validation_years']; history=config('features')['price_history']
    # No final outcomes enter tuning: physically pass a pre-test table into selection.
    validation_data=data.loc[:pd.Period(e['test_start'])-1].copy()
    specs=[]
    for ex in ['A','B']:
        for fs,features in [('core',core),('international',expanded)]:
            specs.append((ex,fs,features+history if ex=='B' else features))
    specs.append(('B','price_only',history))
    selections=[]; tuning=[]; valpred=[]; folds=[]
    for ex,fs,features in specs:
        for family in ['xgb','ridge']:
            candidates=e['xgb_candidates'] if family=='xgb' else [dict(alpha=a) for a in e['ridge_alphas']]
            scored=[]
            for candidate_id,params in enumerate(candidates):
                p,audit=annual_predictions(validation_data,ex,fs,features,family,params,valyears,'validation')
                m=metrics(p.actual,p.prediction)
                tuning.append(dict(experiment=ex,feature_set=fs,family=family,candidate_id=candidate_id,params=json.dumps(params,sort_keys=True),**m))
                scored.append((m['mae'],candidate_id,params,p,audit))
            score,idx,params,p,audit=min(scored,key=lambda x:(x[0],x[1]))
            selections.append(dict(experiment=ex,feature_set=fs,family=family,features=features,params=params,validation_mae=score,candidate_id=idx))
            valpred.append(p); folds+=audit
            print(f'Validation {ex}/{fs}/{family}: MAE ${score:.3f}',flush=True)
    tuning_df=pd.DataFrame(tuning); tuning_df.to_csv(ROOT/'results/tables/tuning_validation_only.csv',index=False)
    preferred={ex:min([s for s in selections if s['experiment']==ex and s['feature_set']!='price_only'],key=lambda s:s['validation_mae']) for ex in ['A','B']}
    freeze=dict(frozen_at=timestamp(),selection_cutoff='2022-12',test_start=e['test_start'],selections=selections,preferred_by_validation=preferred,
                config_sha256={n:sha(ROOT/f'config/{n}.yaml') for n in ['sources','features','experiment']},
                target_and_snapshot_manifests={'prices':sha(ROOT/'data/raw/price_manifest.json'),'fundamentals':sha(ROOT/'data/snapshots/manifest.json')},
                final_tuning_permitted=False)
    write_json('results/frozen_specification.json',freeze)
    # Final evaluation begins only after the concrete frozen specification is persisted.
    finalyears=list(range(pd.Period(e['test_start']).year,data.index.max().year+1))
    finalpred=[]
    for s in selections:
        p,audit=annual_predictions(data,s['experiment'],s['feature_set'],s['features'],s['family'],s['params'],finalyears,'final_test',True)
        finalpred.append(p); folds+=audit
    predictions=pd.concat(valpred+finalpred+[baselines(validation_data,valyears,'validation'),baselines(data,finalyears,'final_test')],ignore_index=True)
    # Enforce identical evaluated months within each phase/experiment across every model and baseline.
    for _,g in predictions.groupby(['phase','experiment']):
        calendars=[tuple(sorted(h.month)) for _,h in g.groupby('model_id')]
        if len(set(calendars))!=1: raise ValueError('Unequal evaluation calendar')
    predictions['error']=predictions.prediction-predictions.actual
    predictions.to_csv(ROOT/'results/tables/predictions.csv',index=False)
    scores=summarize(predictions); scores.to_csv(ROOT/'results/tables/metrics.csv',index=False)
    write_json('results/tables/fold_audit.json',folds)
    # Group removal: validation-only, expanded specification, fixed chosen settings.
    ablations=[]
    for s in selections:
        if s['feature_set']!='international' or s['family']!='xgb': continue
        groups=manifest.groupby('group').feature.apply(list).to_dict()
        for group,cols in groups.items():
            features=[c for c in s['features'] if c not in cols]
            p,_=annual_predictions(validation_data,s['experiment'],'without_'+group,features,'xgb',s['params'],valyears,'validation')
            a=metrics(p.actual,p.prediction)
            ablations.append(dict(experiment=s['experiment'],removed_group=group,full_validation_mae=s['validation_mae'],without_group_mae=a['mae'],mae_increase_after_removal=a['mae']-s['validation_mae'],n=a['n'],interpretation='model behavior, not causation; correlated substitutes; fixed hyperparameters'))
    pd.DataFrame(ablations).to_csv(ROOT/'results/tables/validation_group_removal.csv',index=False)
    shocks=[]
    for shock,(start,end) in e['shock_periods'].items():
        subset=predictions[predictions.month.between(start,end)]
        for keys,g in subset.groupby(['phase','experiment','model_id']):
            shocks.append(dict(shock=shock,configured_start=start,configured_end=end,phase=keys[0],experiment=keys[1],model_id=keys[2],**metrics(g.actual,g.prediction)))
    pd.DataFrame(shocks).to_csv(ROOT/'results/tables/shock_diagnostics.csv',index=False)
    return predictions,scores,freeze
