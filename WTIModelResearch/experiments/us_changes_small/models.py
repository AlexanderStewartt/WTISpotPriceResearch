"""Frozen settings, shared calendars, training-only coverage/imputation/scaling."""
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from xgboost import XGBRegressor
from features import HERE,ROOT,RAW_NAMES,SA_NAMES,PRICE_HISTORY

def configuration():
    frozen=json.loads((ROOT/'results/frozen_specification.json').read_text())
    e=json.loads((ROOT/'config/experiment.yaml').read_text())
    prior={(s['feature_set'],s['family']):s for s in frozen['selections'] if s['experiment']=='B'}
    manifest=pd.read_csv(ROOT/'results/tables/feature_manifest.csv')
    core=manifest[manifest.feature_set.eq('core')].feature.tolist()
    assert prior[('core','xgb')]['features']==core+PRICE_HISTORY
    assert json.loads((ROOT/'config/features.yaml').read_text())['price_history']==PRICE_HISTORY
    variants={name:cols for name,cols in [('raw',RAW_NAMES),('adjusted',SA_NAMES),('both',RAW_NAMES+SA_NAMES)]}
    for name in ['raw','adjusted','both']:variants[name+'_history']=variants[name]+PRICE_HISTORY
    variants['price_only']=PRICE_HISTORY;variants['original_core']=core+PRICE_HISTORY
    plan=dict(label='Hindsight/oracle B; no tuning; all predefined models evaluated',start='2000-01',end='2026-06',
        validation_years=list(range(2016,2023)),exploratory_years=list(range(2023,2027)),variants=variants,
        raw_features=RAW_NAMES,adjusted_features=SA_NAMES,price_history=PRICE_HISTORY,
        price_history_definitions=['price(t-1)','price(t-1)-price(t-2)','price(t-2)-price(t-3)'],
        target='official monthly WTI(t)-official monthly WTI(t-1)',reconstruction='previous actual monthly WTI+predicted dollar change',
        seed=e['seed'],xgb_common=e['xgb_common'],coverage_min=e['coverage_min'],minimum_numeric_train_months=e['minimum_numeric_train_months'],
        frozen_parameters={key:{family:prior[(key,family)]['params'] for family in ['xgb','ridge']} for key in ['core','price_only']},
        primary_anchor_is_model_predictor=False,seasonal_lookback_years=5,seasonal_minimum=3,
        neutral_tolerance=.01,large_move_threshold=5,signed_error='actual minus predicted',
        paired_difference='model error minus comparator error; negative improves',
        selection='One lowest validation-MAE compact configuration per family among six predefined configurations; deterministic order breaks ties; used only for charts, every result retained',
        final_pristine=False,hyperparameter_tuning=False)
    (HERE/'config.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
    return plan

def metric(frame):
    err=frame.signed_error.to_numpy();actual=frame.actual_change.to_numpy();pred=frame.predicted_change.to_numpy()
    direction=lambda v:np.where(abs(v)<=.01,0,np.sign(v))
    return dict(n=len(frame),mae=float(abs(err).mean()),rmse=float(np.sqrt((err**2).mean())),bias=float(err.mean()),
        directional_accuracy=float((direction(actual)==direction(pred)).mean()),neutral_predictions=int((abs(pred)<=.01).sum()),
        actual_change_sd=float(np.std(actual,ddof=1)),predicted_change_sd=float(np.std(pred,ddof=1)),
        change_sd_ratio=float(np.std(pred,ddof=1)/np.std(actual,ddof=1)))

def fit(train,test,candidates,family,params,plan):
    if train.index.max()>=test.index.min():raise ValueError('Nonchronological preprocessing')
    if any(c in ['wti_price','price_change'] for c in candidates):raise ValueError('Current price target in predictors')
    selected=[c for c in candidates if train[c].notna().mean()>=plan['coverage_min'] and train[c].count()>=plan['minimum_numeric_train_months']]
    if not selected:raise ValueError('No training-supported features')
    if family=='xgb':model=XGBRegressor(**plan['xgb_common'],**params,random_state=plan['seed'])
    else:model=Pipeline([('impute',SimpleImputer(strategy='median')),('scale',StandardScaler()),('model',Ridge(alpha=params['alpha']))])
    model.fit(train[selected],train.price_change)
    delta=model.predict(test[selected]);price=test.price_lag1.to_numpy()+delta
    return delta,price,model,selected

def run(inputs,verified,plan):
    data=verified.copy()
    for col in RAW_NAMES+SA_NAMES:data[col]=inputs[col]
    eligible=data[['wti_price','price_lag1','price_change']].notna().all(axis=1)
    data=data[eligible]
    pretest=data.loc[:'2022-12'].copy();records=[];audits=[]
    folder=HERE/'models';folder.mkdir(exist_ok=True)
    def stage(source,years,phase):
        if phase=='validation' and source.index.max()>=pd.Period('2023-01'):raise ValueError('Exploratory outcomes entered development')
        for family in ['xgb','ridge']:
            for variant,candidates in plan['variants'].items():
                params=plan['frozen_parameters']['price_only' if variant=='price_only' else 'core'][family]
                for year in years:
                    train=source[source.index.year<year];test=source[source.index.year==year]
                    if test.empty:continue
                    delta,price,model,selected=fit(train,test,candidates,family,params,plan)
                    audit=dict(phase=phase,family=family,variant=variant,year=year,train_start=str(train.index.min()),train_end=str(train.index.max()),train_months=train.index.astype(str).tolist(),train_n=len(train),eval_start=str(test.index.min()),eval_end=str(test.index.max()),eval_months=test.index.astype(str).tolist(),eval_n=len(test),
                        candidates=candidates,selected_features=selected,dropped_features=[c for c in candidates if c not in selected],
                        entirely_unavailable_training=[c for c in candidates if train[c].notna().sum()==0],
                        feature_training_coverage={c:dict(numeric=int(train[c].count()),missing=int(train[c].isna().sum()),coverage=float(train[c].notna().mean()),eval_missing=int(test[c].isna().sum())) for c in candidates},params=params,
                        preprocessing='native missing branches' if family=='xgb' else 'training-fitted median imputation and standardization',
                        imputer_medians=dict(zip(selected,model.named_steps['impute'].statistics_)) if family=='ridge' else None,
                        scaler_means=dict(zip(selected,model.named_steps['scale'].mean_)) if family=='ridge' else None,
                        scaler_scales=dict(zip(selected,model.named_steps['scale'].scale_)) if family=='ridge' else None)
                    audits.append(audit)
                    stem=folder/f'{phase}_{variant}_{family}_{year}'
                    if family=='xgb':model.save_model(str(stem)+'.ubj')
                    else:joblib.dump(model,str(stem)+'.joblib')
                    for (month,r),change,pred in zip(test.iterrows(),delta,price):
                        records.append(dict(phase=phase,variant=variant,family=family,month=str(month),year=year,actual_price=r.wti_price,previous_price=r.price_lag1,actual_change=r.price_change,predicted_change=float(change),prediction=float(pred),signed_error=r.wti_price-float(pred)))
                g=pd.DataFrame(records);g=g[(g.phase==phase)&g.variant.eq(variant)&g.family.eq(family)]
                print(f'{phase} {variant}/{family}: MAE {metric(g)["mae"]:.3f}',flush=True)
        for year in years:
            for month,r in source[source.index.year==year].iterrows():
                records.append(dict(phase=phase,variant='persistence',family='baseline',month=str(month),year=year,actual_price=r.wti_price,previous_price=r.price_lag1,actual_change=r.price_change,predicted_change=0.,prediction=r.price_lag1,signed_error=r.price_change))
    stage(pretest,plan['validation_years'],'validation')
    pd.DataFrame(records).to_csv(HERE/'validation_predictions_before_exploratory.csv',index=False)
    compact=[c for c in plan['variants'] if c not in ['price_only','original_core']]
    val=pd.DataFrame(records);selection={}
    for family in ['xgb','ridge']:
        rows=[(metric(val[(val.family==family)&(val.variant==v)])['mae'],i,v) for i,v in enumerate(compact)]
        selection[family]=min(rows)[2]
    (HERE/'validation_selection.json').write_text(json.dumps(dict(selection_cutoff='2022-12',selected_compact=selection,all_parameters_predefined=True,no_tuning=True),indent=2),encoding='utf-8')
    # Every predefined configuration, not only chart selections, is evaluated afterward.
    stage(data,plan['exploratory_years'],'exploratory')
    predictions=pd.DataFrame(records);predictions.to_csv(HERE/'predictions.csv',index=False)
    (HERE/'fold_audit.json').write_text(json.dumps(audits,indent=2),encoding='utf-8')
    return predictions,selection
