"""Controlled target bridges, fixed feature comparisons, small validation tuning."""
import json
import joblib
import numpy as np
import pandas as pd
from src.common import ROOT, config, timestamp
from src.modeling.models import fit_predict
from src.modeling.experiment import split_year
from src.features.engineered import RESULTS

def scores(frame):
    error=frame.actual-frame.prediction
    actual_change=frame.actual-frame.previous_price
    pred_change=frame.prediction-frame.previous_price
    sign=lambda a:np.where(abs(a)<=.01,0,np.sign(a))
    return dict(n=len(frame),mae=float(abs(error).mean()),rmse=float(np.sqrt((error**2).mean())),bias=float(error.mean()),
                change_mae=float(abs(actual_change-pred_change).mean()),direction_accuracy=float((sign(actual_change)==sign(pred_change)).mean()),
                price_sd_ratio=float(frame.prediction.std()/frame.actual.std()),change_sd_ratio=float(pred_change.std()/actual_change.std()))

def paired(a,b):
    a=a.set_index('month').sort_index();b=b.set_index('month').sort_index()
    if not a.index.equals(b.index) or not np.allclose(a.actual,b.actual):raise ValueError('Unmatched paired targets/calendar')
    return scores(b)['mae']-scores(a)['mae']

def run(matrix, original, manifest):
    frozen=json.loads((ROOT/'results/frozen_specification.json').read_text(encoding='utf-8'))
    specs={(s['experiment'],s['feature_set'],s['family']):s for s in frozen['selections']}
    original_manifest=pd.read_csv(ROOT/'results/tables/feature_manifest.csv')
    core=original_manifest[original_manifest.feature_set.eq('core')].feature.tolist()
    international=original_manifest.feature.tolist()
    physical=manifest[manifest.number.le(14)].feature.tolist()
    groups=manifest[manifest.number.ge(15)].groupby('group').feature.apply(list).to_dict()
    ext=manifest[manifest.number.ge(15)].feature.tolist()
    history=config('features')['price_history']
    levels=['stocks_us_commercial','stocks_cushing','demand_us_total_petroleum','refinery_us_crude_inputs_refiner_blender']
    sets={'original':core,'original_international':international,
          'compact':levels+['supply_USA','supply_CAN','season_sin','season_cos']+physical,
          'compact_small':levels+['season_sin','season_cos']+physical,
          'original_plus14':core+physical,'international_plus14':international+physical}
    common_mask=matrix[ext].notna().all(axis=1)
    common_months=matrix.index[common_mask]
    common_start=common_months.min();common_end=common_months.max()
    plan=dict(recorded_before_modeling_at=timestamp(),seed=1729,canonical_target='EIA official monthly RWTC',
        validation_years=list(range(2016,2023)),feature_sets=sets,external_groups=groups,
        external_common_start=str(common_start),external_common_end=str(common_end),external_calendar_policy='Require all seven external fields observed; same restricted training/evaluation calendar for all common-period controls, individual groups and all-groups model',
        compact_choice='lowest fixed-setting validation MAE of compact and compact_small independently in A/B; all candidates retained',
        original_settings={ex:specs[(ex,'core','xgb')]['params'] for ex in ['A','B']},
        tuning='At most best improving fixed configuration per full/common pool and experiment; existing plus two predefined alternatives; annual expanding folds2016-2022; validation MAE selection, RMSE reported; no test selection',
        tuning_alternatives=[dict(max_depth=2,n_estimators=300,min_child_weight=12,reg_lambda=15,reg_alpha=1),dict(max_depth=2,n_estimators=300,min_child_weight=36,reg_lambda=50,reg_alpha=4)],
        price_bands=[40,70],large_move_dollars=5,error_sign='actual minus predicted',
        final_policy='2023-June2026 previously inspected; exploratory only, frozen before scoring; external common period ends at historical balance cutoff')
    (ROOT/'config/feature_sets.yaml').write_text(json.dumps(plan,indent=2),encoding='utf-8')
    preds=[];audits=[];models_dir=RESULTS/'models';models_dir.mkdir(exist_ok=True)
    def evaluate(data,ex,fs,features,family,params,scenario,pool='full',years=range(2016,2023),phase='validation',save=True):
        if phase=='validation' and data.index.max()>=pd.Period('2023-01'):raise ValueError('Final data entered validation development')
        key=f'{ex}_{scenario}_{pool}_{fs}_{family}'
        for prior in preds:
            if len(prior) and prior.model_id.iloc[0]==key and prior.phase.iloc[0]==phase:
                return prior
        rows=[]
        for year in years:
            train,test=split_year(data,year,ex)
            if test.empty:continue
            pred,model,selected=fit_predict(train,test,features,ex,family,params)
            train_pred=model.predict(train[selected])+(train.price_lag1.to_numpy() if ex=='B' else 0)
            record=dict(model_id=key,scenario=scenario,pool=pool,feature_set=fs,experiment=ex,family=family,phase=phase,year=year,
                train_start=str(train.index.min()),train_end=str(train.index.max()),train_n=len(train),eval_start=str(test.index.min()),eval_end=str(test.index.max()),eval_n=len(test),
                candidates=features,selected_features=selected,dropped_features=[c for c in features if c not in selected],params=params,
                train_mae=float(abs(train.wti_price.to_numpy()-train_pred).mean()),
                ridge_imputer_medians=dict(zip(selected,model.named_steps['impute'].statistics_)) if family=='ridge' else None,
                xgb_missing='native learned default branches' if family=='xgb' else None)
            audits.append(record)
            if save:
                stem=models_dir/f'{key}_{phase}_{year}'
                if family=='xgb':model.save_model(str(stem)+'.ubj')
                else:joblib.dump(model,str(stem)+'.joblib')
                (stem.with_suffix('.json')).write_text(json.dumps(record,indent=2),encoding='utf-8')
            for (month,r),p in zip(test.iterrows(),pred):
                rows.append(dict(model_id=key,scenario=scenario,pool=pool,feature_set=fs,experiment=ex,family=family,phase=phase,
                    month=str(month),year=year,actual=r.wti_price,prediction=float(p),previous_price=r.price_lag1,
                    actual_change=r.price_change,predicted_change=float(p)-r.price_lag1,signed_error=r.wti_price-float(p),train_n=len(train),feature_n=len(selected)))
        result=pd.DataFrame(rows);preds.append(result)
        print(f'{phase} {key}: MAE {scores(result)["mae"]:.3f}',flush=True)
        return result
    val=matrix.loc[:'2022-12'].copy();old=original.loc[:'2022-12'].copy()
    # Bridge 1 changes only target values, keeping the old eligibility and lag gaps.
    monthly_old=val.copy()
    for c in ['wti_price','price_lag1','price_change','price_change_lag1','price_change_lag2']:
        monthly_old[c]=monthly_old[c].where(old[c].notna())
    archived=pd.read_csv(ROOT/'results/tables/predictions.csv')
    reconstruction=[]
    for ex in ['A','B']:
        for fs in ['core','international']:
            s=specs[(ex,fs,'xgb')];features=s['features']
            p=evaluate(old,ex,'original' if fs=='core' else 'original_international',features,'xgb',s['params'],'old_target')
            prior=archived[(archived.phase=='validation')&archived.model_id.eq(f'{ex}_{fs}_xgb')].sort_values('month')
            delta=max(abs(p.sort_values('month').prediction.to_numpy()-prior.prediction.to_numpy()))
            if delta>1e-6:raise ValueError('Original XGBoost reproduction failed')
            reconstruction.append(dict(experiment=ex,feature_set=fs,max_prediction_difference=float(delta)))
            evaluate(monthly_old,ex,'original' if fs=='core' else 'original_international',features,'xgb',s['params'],'monthly_old_eligibility')
    fixed={};chosen_compact={};controls={}
    def benches(data,pool):
        for ex in ['A','B']:
            rows=[]
            for year in range(2016,2023):
                train,test=split_year(data,year,ex)
                for m,r in test.iterrows():
                    p=float(r.price_lag1)
                    rows.append(dict(model_id=f'{ex}_canonical_{pool}_persistence',scenario='canonical',pool=pool,feature_set='persistence',experiment=ex,family='baseline',phase='validation',month=str(m),year=year,actual=r.wti_price,prediction=p,previous_price=p,actual_change=r.price_change,predicted_change=0,signed_error=r.wti_price-p,train_n=len(train),feature_n=0))
            preds.append(pd.DataFrame(rows))
        for family in ['xgb','ridge']:
            s=specs[('B','price_only',family)]
            evaluate(data,'B','price_only',history,family,s['params'],'canonical',pool)
    benches(val,'full')
    for ex in ['A','B']:
        hp=specs[(ex,'core','xgb')]['params']
        for fs,features in sets.items():
            adjusted=features+history if ex=='B' else features
            p=evaluate(val,ex,fs,adjusted,'xgb',hp,'canonical')
            fixed[(ex,'full',fs)]=p
        for fs in sets:
            evaluate(val,ex,fs,sets[fs]+history if ex=='B' else sets[fs],'ridge',specs[(ex,'core','ridge')]['params'],'canonical')
        chosen_compact[ex]=min(['compact','compact_small'],key=lambda fs:scores(fixed[(ex,'full',fs)])['mae'])
        controls[(ex,'full')]=fixed[(ex,'full','original')]
    common=val[common_mask.reindex(val.index).fillna(False)].copy()
    benches(common,'external_common')
    for ex in ['A','B']:
        hp=specs[(ex,'core','xgb')]['params'];physical_set=sets[chosen_compact[ex]]
        additions={'original':sets['original'],'compact_physical':physical_set}
        for group,cols in groups.items():additions['external_'+group]=physical_set+cols
        additions['external_all']=physical_set+ext
        for fs,features in additions.items():
            p=evaluate(common,ex,fs,features+history if ex=='B' else features,'xgb',hp,'canonical','external_common')
            fixed[(ex,'external_common',fs)]=p
        controls[(ex,'external_common')]=fixed[(ex,'external_common','original')]
        evaluate(common,ex,'external_all',physical_set+ext+history if ex=='B' else physical_set+ext,'ridge',specs[(ex,'core','ridge')]['params'],'canonical','external_common')
        sets[ex+'_external_sets']=additions
    tuning=[];selected=[]
    for ex in ['A','B']:
        for pool,data in [('full',val),('external_common',common)]:
            candidates=[(fs,p) for (e,po,fs),p in fixed.items() if e==ex and po==pool]
            fs,p=min(candidates,key=lambda a:scores(a[1])['mae'])
            features=(sets[fs] if pool=='full' else sets[ex+'_external_sets'][fs])
            features=features+history if ex=='B' else features
            params=specs[(ex,'core','xgb')]['params'];best=(scores(p)['mae'],params,p,'canonical',fs)
            improving=paired(p,controls[(ex,pool)])>0
            tuning.append(dict(experiment=ex,pool=pool,feature_set=fs,candidate='existing',promising=improving,params=params,**scores(p)))
            if improving:
                for i,hp in enumerate(plan['tuning_alternatives'],1):
                    q=evaluate(data,ex,fs,features,'xgb',hp,'tuned_'+str(i),pool)
                    tuning.append(dict(experiment=ex,pool=pool,feature_set=fs,candidate='alternative_'+str(i),promising=True,params=hp,**scores(q)))
                    if scores(q)['mae']<best[0]:best=(scores(q)['mae'],hp,q,'tuned_'+str(i),fs)
            selected.append(dict(experiment=ex,pool=pool,feature_set=fs,features=features,params=best[1],validation_mae=best[0],model_id=best[2].model_id.iloc[0],scenario=best[3],fixed_model_id=p.model_id.iloc[0]))
    # Persist selection before any exploratory test evaluation.
    freeze=dict(frozen_at=timestamp(),selection_cutoff='2022-12',selected=selected,compact_choices=chosen_compact,original_reproduction=reconstruction,final_pristine=False)
    (RESULTS/'frozen_specification.json').write_text(json.dumps(freeze,indent=2),encoding='utf-8')
    pd.DataFrame(tuning).assign(params=lambda d:d.params.map(lambda x:json.dumps(x,sort_keys=True))).to_csv(RESULTS/'tables/tuning_validation_only.csv',index=False)
    ablation_rows=[]
    group_map={r.feature:r.group for r in manifest.itertuples()}
    for r in original_manifest.itertuples():
        group_map[r.feature]={'us_inventory':'inventory','us_demand':'demand'}.get(r.group,r.group)
    group_map.update({c:'price_history' for c in history})
    for s in selected:
        ex,pool=s['experiment'],s['pool'];data=val if pool=='full' else common
        full=next(p for p in preds if len(p) and p.model_id.iloc[0]==s['model_id'])
        for group in sorted(set(group_map[c] for c in s['features'])):
            cols=[c for c in s['features'] if group_map[c]!=group]
            q=evaluate(data,ex,s['feature_set']+'_without_'+group,cols,'xgb',s['params'],'group_removal',pool,save=False)
            for period in ['pooled']+[str(y) for y in range(2016,2023)]:
                f=full if period=='pooled' else full[full.year.eq(int(period))]
                a=q if period=='pooled' else q[q.year.eq(int(period))]
                if not len(a):continue
                fm,am=scores(f),scores(a);paired(a,f)
                ablation_rows.append(dict(experiment=ex,pool=pool,removed_group=group,period=period,n=len(a),full_mae=fm['mae'],removed_mae=am['mae'],mae_increase_after_removal=am['mae']-fm['mae'],full_rmse=fm['rmse'],removed_rmse=am['rmse'],rmse_increase_after_removal=am['rmse']-fm['rmse']))
    pd.DataFrame(ablation_rows).to_csv(RESULTS/'tables/group_removal.csv',index=False)
    for s in selected:
        ex,pool=s['experiment'],s['pool'];data=matrix if pool=='full' else matrix[common_mask]
        evaluate(data,ex,s['feature_set'],s['features'],'xgb',s['params'],s['scenario'],pool,years=range(2023,2027),phase='exploratory_test')
        evaluate(data,ex,'original',core+history if ex=='B' else core,'xgb',specs[(ex,'core','xgb')]['params'],'canonical',pool,years=range(2023,2027),phase='exploratory_test')
    predictions=pd.concat(preds,ignore_index=True)
    if predictions.duplicated(['model_id','phase','month']).any():raise ValueError('Duplicate prediction months')
    predictions.to_csv(RESULTS/'tables/predictions.csv',index=False)
    (RESULTS/'fold_audit.json').write_text(json.dumps(audits,indent=2),encoding='utf-8')
    rows=[]
    for (phase,model_id),g in predictions.groupby(['phase','model_id']):
        for period in ['pooled']+sorted(g.year.astype(str).unique().tolist()):
            h=g if period=='pooled' else g[g.year.eq(int(period))]
            row={c:g.iloc[0][c] for c in ['experiment','pool','feature_set','family','scenario']}
            row.update(phase=phase,model_id=model_id,period=period,**scores(h));rows.append(row)
    pd.DataFrame(rows).to_csv(RESULTS/'tables/metrics.csv',index=False)
    return predictions,freeze
