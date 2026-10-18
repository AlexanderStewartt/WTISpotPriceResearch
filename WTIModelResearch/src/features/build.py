"""Calendar-aligned fundamentals with measurement-specific aggregation."""
import numpy as np
import pandas as pd
from src.common import ROOT, config, write_json

def unique_series(d, period, value):
    if d[period].duplicated().any():
        raise ValueError('Duplicate/overlapping representation within selected series')
    return pd.Series(pd.to_numeric(d[value],errors='raise').to_numpy(),index=pd.PeriodIndex(d[period],freq='M')).sort_index()

def weekly_month_end(d, measurement_type='stock'):
    if measurement_type != 'stock':
        raise ValueError('Weekly flow aggregation is unsupported; use native monthly flow')
    if d.observation_period.duplicated().any(): raise ValueError('Duplicate weekly measurement dates')
    x=d.copy(); x['measurement_date']=pd.to_datetime(x.observation_period)
    x['month']=x.measurement_date.dt.to_period('M')
    # Latest observation, including a missing reported value; do not substitute an earlier valid week.
    x=x.sort_values('measurement_date').groupby('month',sort=True).tail(1).set_index('month')
    x['days_from_month_end']=[(m.end_time.normalize()-v).days for m,v in zip(x.index,x.measurement_date)]
    if (x.days_from_month_end<0).any(): raise ValueError('Next-month stock used')
    return x[['inventory_million_barrels','measurement_date','days_from_month_end']]

def adjacent_change(s, breaks=()):
    # Require adjacent calendar months even for a sparse caller.
    spacing=pd.Series([m.ordinal for m in s.index],index=s.index).diff().eq(1)
    result=s.diff().where(spacing)
    result.loc[result.index.isin(pd.PeriodIndex(list(breaks),freq='M'))]=np.nan
    return result

def year_change(s, breaks=()):
    result=s-s.reindex(s.index-12).set_axis(s.index)
    for b in breaks:
        p=pd.Period(b,freq='M'); result.loc[(result.index>=p)&(result.index<p+12)]=np.nan
    return result

def build(target):
    f,e=config('features'),config('experiment')
    source={k:pd.read_csv(ROOT/f'data/snapshots/{k}.csv',low_memory=False) for k in config('sources')['sources']}
    grid=pd.period_range('1945-01',target.index.max(),freq='M')
    table=pd.DataFrame(index=grid); table.index.name='month'
    manifest=[]; core=[]; international=[]; anchors=[]
    def add(name,s,group,definition,unit,source_key,source_ids,transform='level',expansion=False,parent=None,issues=''):
        table[name]=s.reindex(grid)
        (international if expansion else core).append(name)
        manifest.append(dict(feature=name,group=group,feature_set='international' if expansion else 'core',definition=definition,
                             unit=unit,source_snapshot=f'data/snapshots/{source_key}.csv' if source_key else '',
                             source_series_ids=';'.join(map(str,source_ids)),transformation=transform,parent_feature=parent or '',
                             inclusion_reason='Predefined source definition and monthly coverage; no final-price selection',known_issues=issues))
    supply=source['supply']
    for country in f['supply_countries']:
        d=supply[supply.country_id.eq(country)]
        if not d.unit.eq('million_barrels_per_day').all() or not d.source_geography_type.eq('Country').all(): raise ValueError('Noncanonical supply')
        name='supply_'+country; s=unique_series(d,'period','production_mbd').reindex(grid)
        anchors.append(s.last_valid_index())
        add(name,s,'supply',f'{country} crude including lease condensate; extraction geography monthly daily-average production','million barrels/day','supply',d.source_series_id.dropna().unique(),issues='Revised history; unresolved pre-2008 North America country/world inconsistency; no country sum used')
        if country in f['supply_changes']:
            add(name+'_change',adjacent_change(s),'supply',f'{country} adjacent monthly production change','million barrels/day','supply',d.source_series_id.dropna().unique(),'current level minus previous calendar-month level',parent=name)
    demand=source['demand_us']
    for measurement in f['us_demand']:
        d=demand[demand.measurement.eq(measurement)]
        if d.series_id.nunique()!=1 or not d.standardized_unit.eq('million_barrels/day').all(): raise ValueError('Demand overlap/unit mismatch')
        name='demand_us_'+measurement; s=unique_series(d,'period','standardized_value').reindex(grid)
        anchors.append(s.last_valid_index())
        add(name,s,'us_demand',d.definition.iloc[0]+'; '+measurement,'million barrels/day','demand_us',d.series_id.unique(),issues='Products supplied proxy, not direct end-user consumption; overlaps primary supply accounting; total and components are separate predictors, never summed')
        if measurement=='total_petroleum':
            add(name+'_yoy',year_change(s,['2021-01']),'us_demand','Same-calendar-month absolute total petroleum products-supplied change','million barrels/day','demand_us',d.series_id.unique(),'current level minus level 12 months earlier; bridges across 2021 methodology break suppressed',parent=name,issues='Source flags a January 2021 methodology change; January–December 2021 YOY missing')
    ref=source['refinery']
    for measurement in f['refinery_measurements']:
        d=ref[ref.measurement_id.eq(measurement)]
        if d.source_series_id.nunique()!=1: raise ValueError('Refinery definitions overlap')
        if measurement=='operable_capacity' and not d.capacity_basis.eq('calendar_day').all(): raise ValueError('Capacity basis mismatch')
        name='refinery_us_'+measurement; s=unique_series(d,'observation_period','standardized_value').reindex(grid)
        anchors.append(s.last_valid_index())
        add(name,s,'refinery',d.measurement_definition.iloc[0],d.standardized_units.iloc[0],'refinery',d.source_series_id.unique(),issues='Native monthly; crude series includes refiner/blender population throughout, no splice to post-2005 refiner-only; gross inputs and matched operable calendar-day capacity distinct; annual/stream-day/operating capacity excluded')
    metadata=pd.DataFrame(index=grid)
    for sid in f['us_stocks']:
        d=source['inventory_us'][source['inventory_us'].series_id.eq(sid)]
        x=weekly_month_end(d); s=x.inventory_million_barrels.reindex(grid)
        name='stocks_us_commercial' if sid=='WCESTUS1' else 'stocks_cushing'
        anchors.append(s.last_valid_index())
        metadata[name+'_measurement_date']=x.measurement_date.reindex(grid)
        metadata[name+'_days_from_month_end']=x.days_from_month_end.reindex(grid)
        add(name,s,'us_inventory',d.product_definition.iloc[0],'million barrels','inventory_us',[sid],'latest weekly measurement dated within calendar month',issues='Cushing is part of national stocks; never added. Cushing begins April 2004; early measurements approximate month-end. Commercial crude excludes lease stocks from January 2005')
        add(name+'_change',adjacent_change(s,['2005-01'] if sid=='WCESTUS1' else []),'us_inventory','Change between adjacent in-month stock approximations; positive build, negative draw','million barrels','inventory_us',[sid],'current approximation minus previous month approximation; commercial January 2005 break suppressed',parent=name)
    for country in f['international_demand_countries']:
        d=source['demand_intl'][source['demand_intl'].geography_id.eq(country)]
        if d.series_id.nunique()!=1 or not d.original_unit.eq('KBD').all(): raise ValueError('Alternative JODI representation')
        s=unique_series(d,'period','standardized_value')
        add('intl_demand_'+country,s,'international_demand',d.definition.iloc[0]+'; '+country+' total oil demand','million barrels/day','demand_intl',d.series_id.unique(),expansion=True,issues='JODI country-specific refinery fuel/bunkers/direct use/biofuels and quality codes. CN apparent balance demand, Jan/Feb disaggregation since 2015; IN unassessed and trailing gaps; GB collection break January 2013. No harmonized global sum')
    for country in f['international_stock_countries']:
        d=source['inventory_intl'][source['inventory_intl'].country_id.eq(country)]
        if d.series_id.nunique()!=1 or not d.original_units.eq('KBBL').all(): raise ValueError('Alternative stock units')
        add('intl_stocks_'+country,unique_series(d,'observation_month','inventory_million_barrels'),'international_inventory',country+' crude including lease condensate excluding NGL; primary calendar-month closing stocks','million barrels','inventory_intl',d.series_id.unique(),expansion=True,issues='Government holdings may be included; commercial-only scope not established; assessment and methodology flags retained in snapshot; no country sums')
    for name,trig in [('season_sin',np.sin),('season_cos',np.cos)]:
        s=pd.Series(trig(2*np.pi*grid.month/12),index=grid)
        add(name,s,'calendar','Deterministic month-of-year seasonality','unitless','',[], 'sin/cos(2*pi*calendar_month/12)')
    table['wti_price']=target.wti_price.where(target.eligible_target).reindex(grid)
    table['price_lag1']=table.wti_price.shift(1)
    table['price_change']=table.wti_price-table.price_lag1
    table['price_change_lag1']=table.price_change.shift(1)
    table['price_change_lag2']=table.price_change.shift(2)
    end=min(anchors)
    table=table.loc[pd.Period(e['start']):end].copy()
    metadata.loc[table.index].to_csv(ROOT/'data/processed/stock_measurement_metadata.csv',index_label='month')
    table.to_csv(ROOT/'data/processed/monthly_features_target.csv')
    fm=pd.DataFrame(manifest)
    for col in ['first_numeric','last_numeric','numeric_months','missing_months','coverage_initial_train','coverage_full_sample']:
        fm[col]='' if col in ['first_numeric','last_numeric'] else np.nan
    train=table.loc[:e['initial_train_end']]
    for i,r in fm.iterrows():
        s=table[r.feature]; fm.loc[i,'first_numeric']=str(s.first_valid_index()); fm.loc[i,'last_numeric']=str(s.last_valid_index())
        fm.loc[i,'numeric_months']=s.count(); fm.loc[i,'missing_months']=s.isna().sum()
        fm.loc[i,'coverage_initial_train']=train[r.feature].notna().mean(); fm.loc[i,'coverage_full_sample']=s.notna().mean()
    fm.to_csv(ROOT/'results/tables/feature_manifest.csv',index=False)
    price_manifest=[]
    for name,transformation in [('price_lag1','eligible available-daily monthly mean at t-1'),('price_change_lag1','monthly dollar change at t-1: price(t-1) minus price(t-2)'),('price_change_lag2','monthly dollar change at t-2: price(t-2) minus price(t-3)')]:
        s=table[name]
        price_manifest.append(dict(feature=name,group='price_history',feature_set='B and price-only only; forbidden in A',unit='dollars/barrel',source='Official EIA RWTC available-daily monthly means',source_manifest='data/raw/price_manifest.json',transformation=transformation,inclusion_reason='Isolate fundamentals added value beyond lagged prices; current target excluded',first_numeric=str(s.first_valid_index()),last_numeric=str(s.last_valid_index()),numeric_months=int(s.count()),missing_months=int(s.isna().sum()),coverage_initial_train=float(train[name].notna().mean()),known_issues='A materially incomplete month remains unavailable as a lag; no gap bridging, log or percentage transformation'))
    pd.DataFrame(price_manifest).to_csv(ROOT/'results/tables/price_history_manifest.csv',index=False)
    quality=[]
    for key,d in source.items():
        for col in ['status','status_code','source_assessment_code','quality_code','source_quality_status','missingness_flag','methodology_change_flag','validation_flag']:
            if col in d:
                for value,n in d[col].fillna('not supplied').astype(str).value_counts().items():
                    quality.append(dict(source=key,field=col,value=value,rows=int(n)))
    pd.DataFrame(quality).to_csv(ROOT/'results/tables/source_quality_summary.csv',index=False)
    exclusions=[]
    for m,r in target.loc[pd.Period(e['start']):].iterrows():
        reason='unfinished calendar month' if r.unfinished_month else ('after common core-data endpoint' if m>end else ('materially incomplete target' if not r.eligible_target else ''))
        if reason: exclusions.append(dict(month=str(m),experiment='A and B',reason=reason))
    for m in table.index[table.wti_price.notna() & table.price_lag1.isna()]:
        exclusions.append(dict(month=str(m),experiment='B only',reason='Previous calendar-month target materially incomplete; dollar-change response unavailable'))
    pd.DataFrame(exclusions,columns=['month','experiment','reason']).sort_values(['month','experiment']).to_csv(ROOT/'results/tables/excluded_months.csv',index=False)
    eligibility=pd.DataFrame(index=table.index)
    eligibility['eligible_A']=table.wti_price.notna()
    eligibility['eligible_B']=table[['wti_price','price_lag1']].notna().all(axis=1)
    eligibility['phase']=np.where(table.index.year<2016,'initial_training',np.where(table.index.year<2023,'validation','final_test'))
    eligibility.to_csv(ROOT/'results/tables/month_eligibility.csv',index_label='month')
    write_json('results/tables/integration_summary.json',dict(start=str(table.index.min()),end=str(end),calendar_rows=len(table),eligible_A=int(table.wti_price.notna().sum()),eligible_B=int(table[['wti_price','price_lag1']].notna().all(axis=1).sum()),core_candidates=len(core),international_candidates=len(international),anchor_policy='minimum latest numeric month across selected core level series; international sparse features never restrict row calendar'))
    return table,core,core+international,fm
