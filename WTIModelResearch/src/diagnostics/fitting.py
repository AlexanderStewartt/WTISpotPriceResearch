"""Small recorded validation-only experiments; never write original models or results."""
import numpy as np
import pandas as pd
from src.modeling.experiment import split_year
from src.modeling.models import fit_predict
from src.diagnostics.calculations import measures
from src.diagnostics.io import csv,write_json

def evaluate(data,selection,years,params=None,window=None,variant='existing',purpose='reconstruction',drop=()):
    if data.index.max()>=pd.Period('2023-01'): raise ValueError('Diagnostic fitting received final-test data')
    params=selection['params'] if params is None else params
    features=[x for x in selection['features'] if x not in drop]
    records=[]; training=[]; audits=[]; models={}
    for year in years:
        train,test=split_year(data,year,selection['experiment'])
        if window and window!='expanding':
            train=train[train.index>=pd.Period(f'{year}-01')-int(window)]
        p,model,selected=fit_predict(train,test,features,selection['experiment'],selection['family'],params)
        ex=selection['experiment']; response='wti_price' if ex=='A' else 'price_change'
        tp=model.predict(train[selected]); vp=p
        if ex=='B': tp=tp+train.price_lag1.to_numpy()
        tm=measures(train.wti_price,tp);vm=measures(test.wti_price,vp)
        training.append(dict(experiment=ex,feature_set=selection['feature_set'],family=selection['family'],variant=variant,purpose=purpose,window=window or 'expanding',year=year,
                             train_n=len(train),validation_n=len(test),train_mae=tm['mae'],train_rmse=tm['rmse'],train_bias=tm['bias'],validation_mae=vm['mae'],validation_rmse=vm['rmse'],validation_bias=vm['bias']))
        for month,prediction in zip(test.index,vp):
            records.append(dict(month=str(month),year=year,phase='validation',experiment=ex,feature_set=selection['feature_set'],model=selection['family'],
                                model_id=f"{ex}_{selection['feature_set']}_{selection['family']}",variant=variant,purpose=purpose,window=window or 'expanding',actual=float(test.loc[month,'wti_price']),
                                prediction=float(prediction),previous_price=float(test.loc[month,'price_lag1']),actual_change=float(test.loc[month,'price_change']),
                                predicted_change=float(prediction-test.loc[month,'price_lag1']),signed_error=float(test.loc[month,'wti_price']-prediction)))
        audit=dict(purpose=purpose,variant=variant,window=window or 'expanding',experiment=ex,feature_set=selection['feature_set'],family=selection['family'],year=year,
                   train_start=str(train.index.min()),train_end=str(train.index.max()),train_n=len(train),eval_start=str(test.index.min()),eval_end=str(test.index.max()),eval_n=len(test),features=selected,
                   candidate_features=features,dropped_for_training_coverage=[x for x in features if x not in selected],params=params,fit_target=response)
        audits.append(audit);models[year]=(model,selected,train,test)
    return pd.DataFrame(records),pd.DataFrame(training),audits,models

def reconstruct(data,frozen,original):
    rows=[];stats=[];audits=[];model_cache={};checks=[]
    for s in frozen['selections']:
        p,t,a,m=evaluate(data,s,range(2016,2023))
        key=(s['experiment'],s['feature_set'],s['family']);model_cache[key]=m
        old=original[original.model_id.eq(f"{key[0]}_{key[1]}_{key[2]}")].set_index('month').sort_index()
        new=p.set_index('month').sort_index()
        if not new.index.equals(old.index): raise ValueError('Original validation calendar does not reconstruct')
        difference=float(np.max(np.abs(new.prediction-old.prediction)))
        if difference>1e-6: raise ValueError('Original validation prediction does not reconstruct')
        checks.append(dict(model_id=p.model_id.iloc[0],n=len(p),maximum_prediction_difference=difference))
        rows.append(p);stats.append(t);audits+=a
        print('Reconstructed validation '+p.model_id.iloc[0],flush=True)
    csv('training_vs_validation.csv',pd.concat(stats,ignore_index=True))
    csv('original_validation_reconstruction.csv',pd.DataFrame(checks))
    return pd.concat(rows,ignore_index=True),model_cache,audits

def complexity(data,frozen,plan):
    records=[];stats=[];audits=[];summary=[]
    for specification in plan['complexity_specs']:
        s=next(s for s in frozen['selections'] if s['experiment']==specification['experiment'] and s['feature_set']==specification['feature_set'] and s['family']=='xgb')
        for variant,params in specification['candidates'].items():
            p,t,a,_=evaluate(data,s,plan['validation_years'],params=params,variant=variant,purpose='complexity')
            records.append(p);stats.append(t);audits+=a
            summary.append(dict(experiment=s['experiment'],feature_set=s['feature_set'],variant=variant,**measures(p.actual,p.prediction),
                                mean_train_mae=float(np.average(t.train_mae,weights=t.train_n)),mean_train_rmse=float(np.sqrt(np.average(t.train_rmse**2,weights=t.train_n))),
                                interpretation='training aggregates count repeated observations across expanding fits; descriptive only'))
            print(f"Complexity {s['experiment']}/{s['feature_set']}/{variant}: MAE {summary[-1]['mae']:.3f}",flush=True)
    csv('complexity_predictions.csv',pd.concat(records,ignore_index=True));csv('complexity_by_fold.csv',pd.concat(stats,ignore_index=True));csv('complexity_summary.csv',pd.DataFrame(summary))
    return audits

def learning(data,frozen,plan):
    p_all=[];stats=[];audits=[];summary=[]
    l=plan['learning_curve']
    for ex in l['experiments']:
        for family in l['families']:
            s=next(s for s in frozen['selections'] if s['experiment']==ex and s['feature_set']=='core' and s['family']==family)
            months=None
            for window in l['training_calendar_months']:
                p,t,a,_=evaluate(data,s,l['evaluation_years'],window=window,purpose='learning_curve')
                calendar=tuple(p.month)
                if months is not None and calendar!=months: raise ValueError('Learning curve evaluation calendar differs')
                months=calendar
                p_all.append(p);stats.append(t);audits+=a
                summary.append(dict(experiment=ex,family=family,window=str(window),**measures(p.actual,p.prediction),mean_train_n=t.train_n.mean(),
                                    mean_train_mae=float(np.average(t.train_mae,weights=t.train_n)),mean_train_rmse=float(np.sqrt(np.average(t.train_rmse**2,weights=t.train_n)))))
    csv('learning_curve_predictions.csv',pd.concat(p_all,ignore_index=True));csv('learning_curve_folds.csv',pd.concat(stats,ignore_index=True));csv('learning_curve_summary.csv',pd.DataFrame(summary))
    return audits

def groups(data,frozen,manifest,original,existing):
    group_map=manifest.groupby('group').feature.apply(list).to_dict()
    group_map['international_all']=group_map['international_demand']+group_map['international_inventory']
    rows=[];preds=[];audits=[];reused=[]
    for ex in ['A','B']:
        s=next(s for s in frozen['selections'] if s['experiment']==ex and s['feature_set']=='international' and s['family']=='xgb')
        full=original[original.model_id.eq(f'{ex}_international_xgb')]
        fm=measures(full.actual,full.prediction)
        for group,cols in group_map.items():
            p,_,a,_=evaluate(data,s,range(2016,2023),drop=cols,variant='without_'+group,purpose='group_removal')
            if tuple(sorted(p.month))!=tuple(sorted(full.month)): raise ValueError('Group comparison samples differ')
            pm=measures(p.actual,p.prediction)
            old=existing[(existing.experiment==ex)&existing.removed_group.eq(group)]
            reuse=None
            if not old.empty:
                oldrow=old.iloc[0]
                if abs(oldrow.without_group_mae-pm['mae'])>1e-6 or abs(oldrow.full_validation_mae-fm['mae'])>1e-6: raise ValueError('Existing group result disagrees with reconstructed protocol')
                reuse=float(oldrow.without_group_mae)
                reused.append(dict(experiment=ex,group=group,reused_pooled_mae=reuse,maximum_difference=abs(reuse-pm['mae']),reason='Original pooled MAE valid; monthly predictions/yearly/RMSE absent, reconstructed as supplements'))
            for year in ['pooled',*range(2016,2023)]:
                pg=p if year=='pooled' else p[p.year==year];fg=full if year=='pooled' else full[full.year==year]
                fmetric=measures(fg.actual,fg.prediction);rmetric=measures(pg.actual,pg.prediction)
                rows.append(dict(experiment=ex,removed_group=group,period=str(year),n=len(pg),full_mae=fmetric['mae'],removed_mae=reuse if year=='pooled' and reuse is not None else rmetric['mae'],
                                 mae_increase_after_removal=rmetric['mae']-fmetric['mae'],full_rmse=fmetric['rmse'],removed_rmse=rmetric['rmse'],rmse_increase_after_removal=rmetric['rmse']-fmetric['rmse'],
                                 source='reuse original pooled MAE plus reconstructed detail' if reuse is not None else 'new combined-international diagnostic',settings='original expanded XGBoost, fixed'))
            p['removed_group']=group;preds.append(p);audits+=a
    csv('group_removal.csv',pd.DataFrame(rows));csv('group_removal_predictions.csv',pd.concat(preds,ignore_index=True));csv('reused_group_results.csv',pd.DataFrame(reused))
    return audits
