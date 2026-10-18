import json
import joblib
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor
from src.common import ROOT
from src.diagnostics.io import csv,write_json
from src.diagnostics.calculations import measures,pair_baseline,compression,error_runs,lag_pairs,rolling_errors

def bins(frame):
    d=frame.copy()
    d['price_bin']=pd.cut(d.actual,[-np.inf,40,70,np.inf],labels=['low <=40','middle 40–70','high >70'],right=True).astype(str)
    c=d.actual_change
    d['change_bin']=np.select([c<=-5,(c>-5)&(c<-.01),c.abs()<=.01,(c>.01)&(c<5),c>=5],['large fall <=-5','small fall','tie |change|<=.01','small rise','large rise >=5'],default='unknown')
    return d

def original_checks(data,pred,frozen,folds):
    checks=[]
    stored=pd.read_csv(ROOT/'results/tables/metrics.csv',dtype={'period':str})
    for keys,g in pred.groupby(['phase','experiment','model_id']):
        if g.month.duplicated().any(): raise ValueError('Repeated model-month')
        target=data.reindex(pd.PeriodIndex(g.month,freq='M'))
        if not np.allclose(g.actual,target.wti_price.to_numpy(),atol=1e-9): raise ValueError('Saved target alignment mismatch')
        if not np.allclose(g.previous_price,target.price_lag1.to_numpy(),atol=1e-9): raise ValueError('Saved lag alignment mismatch')
        if not np.allclose(g.error,-g.signed_error,atol=1e-9): raise ValueError('Original versus diagnostic error sign mismatch')
        r=stored[(stored.phase==keys[0])&(stored.experiment==keys[1])&stored.model_id.eq(keys[2])&stored.period.eq('pooled')].iloc[0]
        m=measures(g.actual,g.prediction)
        if abs(m['mae']-r.mae)>1e-9 or abs(m['rmse']-r.rmse)>1e-9: raise ValueError('Saved metrics mismatch')
        checks.append(dict(check='saved_prediction_target_metrics',phase=keys[0],model_id=keys[2],n=len(g),maximum_difference=abs(m['mae']-r.mae)))
    for fold in folds:
        if fold['train_end']>=fold['eval_start']: raise ValueError('Fold chronology mismatch')
        s=next(s for s in frozen['selections'] if s['experiment']==fold['experiment'] and s['feature_set']==fold['feature_set'] and s['family']==fold['family'])
        if s['params']!=fold['params'] or any(f in ['wti_price','price_change'] for f in fold['selected_features']): raise ValueError('Frozen settings or target exclusion mismatch')
        if fold['phase']!='final_test': continue
        stem=f"{fold['experiment']}_{fold['feature_set']}_{fold['family']}_{fold['year']}"
        sidecar=json.loads((ROOT/f'results/models/{stem}.json').read_text())
        if sidecar!=fold: raise ValueError('Model sidecar differs from fold audit')
        if fold['family']=='xgb':
            model=XGBRegressor();model.load_model(ROOT/f'results/models/{stem}.ubj')
            if model.get_booster().num_boosted_rounds()!=s['params']['n_estimators']: raise ValueError('Wrong XGBoost tree count')
        else:
            model=joblib.load(ROOT/f'results/models/{stem}.joblib')
            if model['model'].alpha!=s['params']['alpha']: raise ValueError('Wrong Ridge penalty')
        g=pred[pred.model_id.eq(stem.rsplit('_',1)[0])&pred.year.eq(fold['year'])&pred.phase.eq('final_test')].sort_values('month')
        x=data.reindex(pd.PeriodIndex(g.month,freq='M'))
        estimate=model.predict(x[fold['selected_features']])
        if fold['experiment']=='B': estimate=estimate+x.price_lag1.to_numpy()
        difference=float(np.max(np.abs(estimate-g.prediction.to_numpy())))
        if difference>1e-6: raise ValueError('Saved model artifact predictions mismatch')
        checks.append(dict(check='original_final_model_artifact_only',phase='final_test',model_id=stem,n=len(g),maximum_difference=difference))
    csv('original_consistency_checks.csv',pd.DataFrame(checks))

def describe(pred,plan,data):
    metrics=[];ranges=[];regimes=[];paired=[];comparisons=[];autocorrelation=[];runs=[];rolling=[];leadlag=[];moves=[]
    for keys,g in pred.groupby(['phase','experiment','model_id']):
        phase,ex,mid=keys;meta=dict(phase=phase,experiment=ex,model_id=mid,feature_set=g.feature_set.iloc[0],family=g.model.iloc[0])
        for period in ['pooled',*sorted(g.year.unique())]:
            h=g if period=='pooled' else g[g.year==period]
            metrics.append(dict(**meta,period=str(period),**measures(h.actual,h.prediction)))
        ranges.append(dict(**meta,response='price',**compression(g.actual,g.prediction)))
        if ex=='B': ranges.append(dict(**meta,response='change',**compression(g.actual_change,g.predicted_change)))
        for binning in ['price_bin','change_bin']:
            for condition,h in g.groupby(binning):
                values=h.actual if binning=='price_bin' else h.actual_change
                forecasts=h.prediction if binning=='price_bin' else h.predicted_change
                regimes.append(dict(**meta,binning=binning,condition=condition,**measures(h.actual,h.prediction),actual_average=values.mean(),predicted_average=forecasts.mean()))
        if phase!='validation': continue
        if g.feature_set.iloc[0]!='baseline':
            names=[f'{ex}_baseline_persistence']
            if ex=='A': names.append('A_baseline_training_mean')
            if ex=='B' and g.feature_set.iloc[0]!='price_only': names.append(f'B_price_only_{g.model.iloc[0]}')
            for baseline in names:
                b=pred[pred.phase.eq(phase)&pred.model_id.eq(baseline)]
                p=pair_baseline(g,b,plan['win_tie_tolerance_dollars']);p['baseline_id']=baseline;paired.append(p)
                for section in ['pooled','year','price_bin','change_bin']:
                    groups=[('pooled',p)] if section=='pooled' else p.groupby(section)
                    for label,h in groups:
                        counts=h.outcome.value_counts()
                        comparisons.append(dict(**meta,baseline_id=baseline,section=section,condition=str(label),n=len(h),model_mae=h.absolute_error.mean(),baseline_mae=h.baseline_absolute_error.mean(),
                                                mean_absolute_error_difference=h.absolute_error_difference.mean(),wins=int(counts.get('win',0)),losses=int(counts.get('loss',0)),ties=int(counts.get('tie',0))))
        acf=lag_pairs(g,6);acf['model_id']=mid;acf['experiment']=ex;autocorrelation.append(acf)
        r=error_runs(g,plan['win_tie_tolerance_dollars']);r['model_id']=mid;r['experiment']=ex;runs.append(r)
        roll=rolling_errors(g,6);roll['model_id']=mid;roll['experiment']=ex;rolling.append(roll)
        # Descriptive associations only. Positive offset compares today's prediction to a later actual.
        h=g.set_index(pd.PeriodIndex(g.month,freq='M')).sort_index()
        for response in (['price','change'] if ex=='B' else ['price']):
            actual=h.actual if response=='price' else h.actual_change
            estimate=h.prediction if response=='price' else h.predicted_change
            for offset in plan['lead_lag_offsets']:
                later=actual.reindex(h.index+offset).set_axis(h.index)
                same_year=np.array([(m+offset).year==m.year for m in h.index])
                z=pd.DataFrame({'prediction':estimate,'actual_shifted':later}).loc[same_year].dropna()
                leadlag.append(dict(experiment=ex,model_id=mid,response=response,actual_offset=offset,n_pairs=len(z),correlation=z.prediction.corr(z.actual_shifted) if z.prediction.std()>0 else np.nan,
                                    interpretation='association only; not shifted accuracy or a model improvement'))
        if ex=='B':
            idx=pd.PeriodIndex(g.month,freq='M');prev_changes=data.reindex(idx).price_change_lag1.to_numpy()
            a=g.actual_change.to_numpy();p=g.predicted_change.to_numpy();sign=lambda x:np.where(np.abs(x)<=.01,0,np.sign(x))
            turns=sign(a)*sign(prev_changes)==-1
            for label,mask in [('turning_month',turns),('large_absolute_change',np.abs(a)>=5),('all',np.ones(len(a),dtype=bool))]:
                moves.append(dict(model_id=mid,condition=label,n=int(mask.sum()),direction_correct=int((sign(a[mask])==sign(p[mask])).sum()),direction_accuracy=float(np.mean(sign(a[mask])==sign(p[mask]))) if mask.sum() else np.nan,
                                  actual_mean_absolute_change=float(np.abs(a[mask]).mean()) if mask.sum() else np.nan,predicted_mean_absolute_change=float(np.abs(p[mask]).mean()) if mask.sum() else np.nan,
                                  near_zero_predictions=int((np.abs(p[mask])<=1).sum()),near_zero_threshold_dollars=1))
    for name,rows in [('metrics.csv',metrics),('compression.csv',ranges),('regime_bias.csv',regimes),('baseline_comparisons.csv',comparisons),('lead_lag_associations.csv',leadlag),('missed_moves.csv',moves)]: csv(name,pd.DataFrame(rows))
    csv('monthly_baseline_differences.csv',pd.concat(paired,ignore_index=True));csv('error_autocorrelation.csv',pd.concat(autocorrelation,ignore_index=True));csv('error_runs.csv',pd.concat(runs,ignore_index=True));csv('rolling_errors.csv',pd.concat(rolling,ignore_index=True))

def feature_correlations(data,manifest,frozen):
    features=manifest.feature.tolist()+['price_lag1','price_change_lag1','price_change_lag2']
    periods={'initial_training_A':data.loc[:'2015-12'].dropna(subset=['wti_price']),
             'initial_training_B':data.loc[:'2015-12'].dropna(subset=['wti_price','price_lag1']),
             'full_sample_predictors_only_descriptive_NOT_selection':data}
    for name,d in periods.items():
        cols=features if name!='initial_training_A' else manifest.feature.tolist()
        corr=d[cols].corr(min_periods=24);counts=d[cols].notna().astype(int).T.dot(d[cols].notna().astype(int))
        corr.to_csv(ROOT/f'results/diagnostics/tables/correlation_{name}.csv',index_label='feature')
        counts.to_csv(ROOT/f'results/diagnostics/tables/correlation_pair_counts_{name}.csv',index_label='feature')

def worst_months(pred,cache,data,manifest,plan):
    v=pred[pred.phase.eq('validation')];summary=[];input_rows=[];flags=[];novelty=[];selected_months={}
    stock=pd.read_csv(ROOT/'data/processed/stock_measurement_metadata.csv',index_col='month')
    target=pd.read_csv(ROOT/'data/processed/target_monthly_audit.csv',index_col='month')
    for ex in ['A','B']:
        candidates=v[(v.experiment==ex)&v.feature_set.eq('core')]
        ranking=candidates.groupby('month').absolute_error.max().sort_values(ascending=False,kind='stable').head(plan['worst_months_per_experiment'])
        selected_months[ex]=ranking.index.tolist()
        for rank,(month,peak) in enumerate(ranking.items(),1):
            g=v[(v.experiment==ex)&v.month.eq(month)]
            row=dict(experiment=ex,rank=rank,month=month,maximum_core_absolute_error=peak,actual_price=g.actual.iloc[0],actual_change=g.actual_change.iloc[0])
            for r in g.itertuples():
                label=r.model_id.removeprefix(ex+'_')
                row[label+'_prediction']=r.prediction;row[label+'_error_actual_minus_predicted']=r.signed_error;row[label+'_absolute_error']=r.absolute_error
            for family in ['xgb','ridge']:
                model,features,train,test=cache[(ex,'core',family)][int(month[:4])]
                x=data.loc[pd.Period(month),features];low=train[features].min();high=train[features].max();outside=(x<low)|(x>high)
                missing=x.isna();row[family+'_missing_inputs']=int(missing.sum());row[family+'_out_of_training_range_features']=int(outside.sum())
                for feature in features:
                    if missing[feature] or outside[feature]:
                        imputation=float(model['impute'].statistics_[features.index(feature)]) if family=='ridge' and missing[feature] else np.nan
                        input_rows.append(dict(experiment=ex,month=month,family=family,feature=feature,value=x[feature],training_min=low[feature],training_max=high[feature],missing=bool(missing[feature]),outside_training_range=bool(outside[feature]),
                                               training_fitted_imputation=imputation,handling='training median' if family=='ridge' and missing[feature] else ('native missing branch' if missing[feature] else 'observed input')))
                imputer=SimpleImputer(strategy='median');a=imputer.fit_transform(train[features]);query=imputer.transform(pd.DataFrame([x],columns=features));scaler=StandardScaler().fit(a);a=scaler.transform(a);query=scaler.transform(query)
                distances=cdist(query,a)[0]/np.sqrt(len(features));order=np.argsort(distances)[:3]
                within=cdist(a,a)/np.sqrt(len(features));np.fill_diagonal(within,np.inf);nearest_train=within.min(axis=1)
                percentile=float(100*np.mean(nearest_train<=distances[order[0]]))
                row[family+'_novelty_percentile']=percentile
                for n,index in enumerate(order,1): novelty.append(dict(experiment=ex,month=month,family=family,neighbor_rank=n,training_neighbor_month=str(train.index[index]),distance=float(distances[index]),training_neighbor_price=float(train.wti_price.iloc[index]),training_neighbor_change=float(train.price_change.iloc[index]),query_nearest_distance_percentile_vs_train_leave_one_out=percentile,training_n=len(train),feature_n=len(features)))
            for column in stock: row[column]=stock.loc[month,column]
            for column in ['daily_count','weekday_fraction','difference_from_eia_monthly','published_monthly_disagreement','materially_incomplete','reported_nonpositive_count']: row['target_'+column]=target.loc[month,column]
            current=data.loc[pd.Period(month)]
            row['refinery_gross_capacity_ratio_minus_reported_utilization_pp']=100*current.refinery_us_gross_inputs/current.refinery_us_operable_capacity-current.refinery_us_utilization
            row['cushing_exceeds_national_crude_stock']=bool(current.stocks_cushing>current.stocks_us_commercial)
            row['selected_demand_components_exceed_total']=bool(current.demand_us_finished_motor_gasoline+current.demand_us_distillate_fuel_oil+current.demand_us_kerosene_type_jet_fuel>current.demand_us_total_petroleum)
            summary.append(row)
    # Source flags inspected once per union month; never consult source modules or raw authenticated responses.
    union=sorted(set(sum(selected_months.values(),[])))
    period_cols={'supply':'period','demand_us':'period','demand_intl':'period','refinery':'observation_period','inventory_intl':'observation_month','inventory_us':'observation_period'}
    flagcols=['status','status_code','quality_code','source_assessment_code','source_quality_status','missingness_flag','methodology_change_flag','validation_flag','source_data_flag_id','source_data_flag_description']
    for key,period_column in period_cols.items():
        d=pd.read_csv(ROOT/f'data/snapshots/{key}.csv',low_memory=False)
        if key=='inventory_us':
            d['month']=pd.to_datetime(d[period_column]).dt.to_period('M').astype(str)
            d=d.sort_values(period_column).groupby(['series_id','month']).tail(1)
        else:d['month']=d[period_column]
        d=d[d.month.isin(union)]
        for r in d.to_dict('records'):
            for col in flagcols:
                value=r.get(col)
                if pd.isna(value) or str(value).strip() in ['','False','false','not_supplied']:continue
                flags.append(dict(month=r['month'],source=key,series_id=r.get('series_id',r.get('source_series_id','')),geography=r.get('country_id',r.get('geography_id',r.get('geographic_id','US'))),field=col,value=str(value)))
    csv('worst_months.csv',pd.DataFrame(summary));csv('worst_input_details.csv',pd.DataFrame(input_rows));csv('worst_source_flags.csv',pd.DataFrame(flags));csv('worst_nearest_training_neighbors.csv',pd.DataFrame(novelty))
    write_json('worst_month_selection.json',dict(ranking='max core XGBoost/Ridge validation absolute error, top ten unique per experiment',months=selected_months,unique_source_audit_months=union,selection_uses_final=False))
