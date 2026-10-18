"""Six compatible monthly differences and their causal seasonal residuals."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RAW_NAMES=['us_crude_production_change_mbd','us_products_supplied_change_mbd',
           'us_refinery_crude_change_mbd','us_commercial_crude_stock_change_mb',
           'us_gasoline_stock_change_mb','us_distillate_stock_change_mb']
SA_NAMES=[n+'_seasonal_adjusted' for n in RAW_NAMES]
PRICE_HISTORY=['price_lag1','price_change_lag1','price_change_lag2']

def dense(series):
    if not isinstance(series.index,pd.PeriodIndex) or series.index.freqstr!='M':
        raise ValueError('Monthly PeriodIndex required')
    if series.index.duplicated().any():raise ValueError('Duplicate source months')
    return series.sort_index().reindex(pd.period_range(series.index.min(),series.index.max(),freq='M'))

def adjacent_change(series,breaks=()):
    s=dense(series);result=s.diff()
    for b in breaks:
        if pd.Period(b,'M') in result.index:result.loc[pd.Period(b,'M')]=np.nan
    return result

def adjust_changes(changes,breaks=()):
    s=dense(changes)
    reference=pd.concat([s.shift(12*k) for k in range(1,6)],axis=1)
    reference.columns=range(5)
    for value in breaks:
        b=pd.Period(value,'M')
        for k in range(1,6):
            reference.loc[(s.index>=b)&(s.index-12*k<b),k-1]=np.nan
    count=reference.count(axis=1)
    mean=reference.mean(axis=1).where(count>=3)
    return s-mean,mean,count

def read_monthly(path):
    d=pd.read_csv(path,index_col='month')
    d.index=pd.PeriodIndex(d.index,freq='M')
    if d.index.duplicated().any():raise ValueError('Duplicate input calendar')
    return d

def one_series(data,filter_column,value,period,numeric,unit_column,unit):
    d=data[data[filter_column].eq(value)]
    if d.empty or not d[unit_column].eq(unit).all() or d[period].duplicated().any():
        raise ValueError('Source definition/unit/calendar mismatch')
    return pd.Series(pd.to_numeric(d[numeric],errors='raise').to_numpy(),
                     index=pd.PeriodIndex(d[period],freq='M'))

def build():
    verified=read_monthly(ROOT/'data/processed/features/monthly_model_matrix.csv')
    context=read_monthly(ROOT/'data/processed/features/all_source_context_and_features.csv')
    flags=read_monthly(ROOT/'data/processed/features/feature_quality_flags.csv')
    demand=pd.read_csv(ROOT/'data/snapshots/demand_us.csv')
    refinery=pd.read_csv(ROOT/'data/snapshots/refinery.csv')
    supply=pd.read_csv(ROOT/'data/snapshots/supply.csv')
    usa=supply[supply.country_id.eq('USA')]
    if not usa.product_definition.eq('crude_plus_lease_condensate').all() or not usa.source_geography_type.eq('Country').all():raise ValueError('Production definition')
    production=one_series(supply,'country_id','USA','period','production_mbd','unit','million_barrels_per_day')
    consumption=one_series(demand,'measurement','total_petroleum','period','standardized_value','standardized_unit','million_barrels/day')
    intake=one_series(refinery,'measurement_id','crude_inputs_refiner_blender','observation_period','standardized_value','standardized_units','million barrels/day')
    if demand[demand.measurement.eq('total_petroleum')].series_id.nunique()!=1 or refinery[refinery.measurement_id.eq('crude_inputs_refiner_blender')].source_series_id.nunique()!=1:raise ValueError('Source aliases')
    series=[production,consumption,intake,context.canonical_crude_stock_raw,context.gasoline_stock_raw,context.distillate_stock_raw]
    boundaries=[[],['2021-01'],[],['2005-01'],[],[]]
    sources=['INTL.57-1-USA-TBPD.M','MTTUPUS2','PET.MCRRIUS2.M',
             'MCESTUS1 from2005; WCESTUS1 latest-in-month weekly before2005','MGTSTUS1','MDISTUS1']
    manifest=[];input_csv=verified[['wti_price','price_lag1','price_change','price_change_lag1','price_change_lag2']].copy()
    audit=pd.DataFrame(index=context.index)
    for name,sa_name,s,breaks,sid in zip(RAW_NAMES,SA_NAMES,series,boundaries,sources):
        raw=adjacent_change(s,breaks);adjusted,mean,count=adjust_changes(raw,breaks)
        input_csv[name]=raw.reindex(input_csv.index);input_csv[sa_name]=adjusted.reindex(input_csv.index)
        audit[name+'_raw_context']=raw.reindex(audit.index)
        audit[name+'_seasonal_reference']=mean.reindex(audit.index)
        audit[name+'_prior_count']=count.reindex(audit.index)
        for feature,formula in [(name,'level(t)-level(t-1)'),(sa_name,'raw_change(t)-mean(raw_change(t-12*k),k=1..5)')]:
            s=input_csv[feature]
            manifest.append(dict(feature=feature,source_series=sid,unit='million barrels/day' if name.endswith('_mbd') else 'million barrels',
                formula=formula,methodology_boundaries=breaks,seasonal_rule='Previous5 same-calendar-month changes; at least3 compatible numeric values; never target/current/future' if feature==sa_name else '',
                source_context_start=str(series[RAW_NAMES.index(name)].index.min()),first_numeric=str(s.first_valid_index()),last_numeric=str(s.last_valid_index()),
                initial_train_numeric=int(s.loc[:'2015-12'].count()),validation_numeric=int(s.loc['2016-01':'2022-12'].count()),exploratory_numeric=int(s.loc['2023-01':].count())))
    assert input_csv.index.equals(pd.period_range('2000-01','2026-06',freq='M'))
    assert input_csv[['wti_price','price_lag1','price_change']].notna().all().all()
    np.testing.assert_allclose(input_csv.price_change,input_csv.wti_price-input_csv.price_lag1)
    input_csv.to_csv(HERE/'inputs.csv',index_label='month')
    audit.to_csv(HERE/'seasonal_reference_audit.csv',index_label='month')
    flags[['crude_stock_basis','crude_stock_measurement_date','crude_stock_age_days','crude_build_rate_approximate']].reindex(input_csv.index).to_csv(HERE/'inventory_quality_flags.csv',index_label='month')
    (HERE/'feature_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return input_csv,verified
