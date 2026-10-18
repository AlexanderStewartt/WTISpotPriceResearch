"""All 21 registered features; calendar-exact causal context and separate quality."""
import json
import zipfile
import numpy as np
import pandas as pd
from src.common import ROOT, sha, config, timestamp
from src.features.build import unique_series, weekly_month_end
from src.integration.target import parse_xls, parse_daily_html, monthly_target
from src.features.external import RAW

OUT = ROOT / 'data/processed/features'
RESULTS = ROOT / 'results/feature_experiments'
GRID = pd.period_range('1945-01','2026-06',freq='M')

def calendar(s):
    if s.index.duplicated().any(): raise ValueError('Duplicate source months')
    return s.reindex(GRID).astype(float)

def seasonal(s, breaks=()):
    """Only t-12,...,t-60; minimum three valid compatible observations."""
    s=s.reindex(pd.period_range(s.index.min(),s.index.max(),freq='M'))
    prior=pd.concat([s.shift(12*k) for k in range(1,6)],axis=1)
    prior.columns=range(5)
    for value in breaks:
        b=pd.Period(value,'M')
        for k in range(1,6):
            prior.loc[(s.index>=b)&(s.index-12*k<b),k-1]=np.nan
    return prior.mean(axis=1).where(prior.count(axis=1)>=3),prior.count(axis=1)

def ratio_change(current, reference):
    return (100*(current/reference-1)).where(reference.notna()&reference.ne(0))

def yoy3(s, breaks=()):
    s=s.reindex(pd.period_range(s.index.min(),s.index.max(),freq='M'))
    current=s.rolling(3,min_periods=3).mean()
    result=ratio_change(current,current.shift(12))
    for value in breaks:
        b=pd.Period(value,'M')
        result.loc[(s.index>=b)&(s.index-14<b)]=np.nan
    return result

def group_change(frame):
    """No partial membership, all six consecutive group levels required."""
    frame=frame.reindex(pd.period_range(frame.index.min(),frame.index.max(),freq='M'))
    total=frame.sum(axis=1,min_count=frame.shape[1])
    return total.rolling(3,min_periods=3).mean()-total.shift(3).rolling(3,min_periods=3).mean()

def eia_stock(name, title):
    a=pd.read_excel(RAW/(name+'.xls'),sheet_name='Data 1',header=None)
    if str(a.iloc[1,1])!=name or title not in str(a.iloc[2,1]) or 'Thousand Barrels' not in str(a.iloc[2,1]):
        raise ValueError('Stock source definition mismatch')
    d=a.iloc[3:,:2].dropna(subset=[0]);dates=pd.to_datetime(d[0]).dt.to_period('M')
    value=pd.to_numeric(d[1].replace({'-':np.nan,'--':np.nan,'W':np.nan}),errors='raise')/1000
    return calendar(pd.Series(value.to_numpy(),index=dates)),str(a.iloc[2,1])

def steo():
    selected=['STEO.PAPR_WORLD.M','STEO.PATC_WORLD.M','STEO.COPS_OPEC.M']
    with zipfile.ZipFile(RAW/'STEO.zip') as z:
        records=[json.loads(line) for line in z.read('STEO.txt').decode('utf-8-sig').splitlines()]
    meta=[];rows=[];result={}
    for sid in selected:
        matches=[r for r in records if r.get('series_id')==sid]
        if len(matches)!=1:raise ValueError('Missing/duplicate STEO series')
        r=matches[0]
        if r['units']!='million barrels per day' or r['f']!='M':raise ValueError('STEO units/frequency')
        cutoff=pd.Period(r['lastHistoricalPeriod'][:4]+'-'+r['lastHistoricalPeriod'][4:],'M')
        pairs=[]
        for period,value in r['data']:
            month=pd.Period(period[:4]+'-'+period[4:],'M')
            value=pd.to_numeric(value,errors='coerce')
            historical=month<=cutoff
            rows.append(dict(series_id=sid,month=str(month),value=value,unit=r['units'],observation_type='historical_estimate' if historical else 'forecast_excluded',last_historical_period=str(cutoff)))
            if historical:pairs.append((month,value))
        result[sid]=calendar(pd.Series(dict(pairs)))
        meta.append({k:v for k,v in r.items() if k!='data'})
    (RESULTS/'steo_series_metadata.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    pd.DataFrame(rows).to_csv(OUT/'steo_observation_audit.csv',index=False)
    return result

def verify_target():
    original=pd.read_csv(ROOT/'data/processed/monthly_features_target.csv',index_col='month')
    original.index=pd.PeriodIndex(original.index,freq='M')
    daily=parse_xls(ROOT/'data/raw/WTI_spot_daily.xls')
    html=parse_daily_html(ROOT/'data/raw/WTI_spot_daily.html')
    pd.testing.assert_frame_equal(daily,html,check_dtype=False)
    rebuilt=monthly_target(daily,config('experiment')['as_of_date'])
    official=parse_xls(ROOT/'data/raw/WTI_spot_monthly.xls')
    monthly=official.set_index(official.date.dt.to_period('M')).price
    audit=pd.read_csv(ROOT/'data/processed/target_monthly_audit.csv',index_col='month')
    audit.index=pd.PeriodIndex(audit.index,freq='M')
    comparison=audit.reindex(original.index).copy()
    comparison['existing_eligible_price']=original.wti_price
    comparison['official_monthly_canonical']=monthly.reindex(original.index)
    comparison['daily_rebuilt_minus_saved']=rebuilt.wti_price.reindex(original.index)-comparison.wti_price
    assert comparison.daily_rebuilt_minus_saved.abs().max()<1e-10
    comparison['canonical_minus_daily_mean']=comparison.official_monthly_canonical-comparison.wti_price
    comparison['recovered_previously_excluded']=comparison.existing_eligible_price.isna()&comparison.official_monthly_canonical.notna()
    comparison.to_csv(RESULTS/'tables/target_comparison.csv',index_label='month')
    info=dict(canonical='Official EIA RWTC monthly unweighted average of daily closing spot prices',
              original_daily_rows=len(daily),daily_representations_identical=True,negative_daily_values=daily[daily.price.lt(0)].astype({'date':str}).to_dict('records'),
              recovered_months=comparison.index[comparison.recovered_previously_excluded].astype(str).tolist(),
              changed_months_over_0_011=int(comparison.canonical_minus_daily_mean.abs().gt(.011).sum()),
              max_absolute_difference=float(comparison.canonical_minus_daily_mean.abs().max()),
              no_price_interpolation=True,no_target_imputation=True,
              unresolved='The two daily downloads share reporting holes. Published monthly averages cannot be reproduced in affected months from those incomplete downloads; exact upstream cause unverified. Same documented averaging convention rules out assuming a volume-weighted methodological explanation.')
    (RESULTS/'target_verification.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
    return original,monthly

def build():
    OUT.mkdir(parents=True,exist_ok=True)
    (RESULTS/'tables').mkdir(parents=True,exist_ok=True)
    original,monthly=verify_target()
    base=pd.DataFrame(index=GRID);quality=pd.DataFrame(index=GRID);registry=[];derived=[];external=[]
    def register(number,name,values,group,unit,formula,source,missing,kind='physical'):
        base[name]=values.reindex(GRID)
        (derived if kind=='physical' else external).append(name)
        registry.append(dict(number=number,feature=name,group=group,unit=unit,formula=formula,source_identifiers=source,missing_rule=missing,
                             status='collected live/source snapshot' if values.notna().any() else 'implemented interface; unavailable',oracle='realized target-month observations and revised estimates; no later observation months'))
    inv=pd.read_csv(ROOT/'data/snapshots/inventory_us.csv')
    # Monthly national definition starts in 2005; explicitly flagged earlier weekly basis.
    crude,title=eia_stock('MCESTUS1','excluding SPR of Crude Oil')
    w=weekly_month_end(inv[inv.series_id.eq('WCESTUS1')])
    early=calendar(w.inventory_million_barrels)
    crude.loc[crude.index<pd.Period('2005-01')]=early.loc[early.index<pd.Period('2005-01')]
    quality['crude_stock_basis']=np.where(GRID<pd.Period('2005-01'),'latest_in_month_weekly_approximation','native_monthly_closing_stock')
    quality['crude_stock_measurement_date']=w.measurement_date.reindex(GRID).where(GRID<pd.Period('2005-01'))
    quality['crude_stock_age_days']=w.days_from_month_end.reindex(GRID).where(GRID<pd.Period('2005-01'))
    quality['crude_build_rate_approximate']=GRID<pd.Period('2005-01')
    cw=weekly_month_end(inv[inv.series_id.eq('W_EPC0_SAX_YCUOK_MBBL')]);cushing=calendar(cw.inventory_million_barrels)
    quality['cushing_stock_basis']='latest_in_month_weekly_approximation; no native monthly series found'
    quality['cushing_stock_measurement_date']=cw.measurement_date.reindex(GRID)
    quality['cushing_stock_age_days']=cw.days_from_month_end.reindex(GRID)
    gas,_=eia_stock('MGTSTUS1','Total Gasoline');dist,_=eia_stock('MDISTUS1','Distillate Fuel Oil')
    for number,name,s,sid,breaks in [(1,'crude_seasonal_pct',crude,'MCESTUS1; before2005 WCESTUS1',['2005-01']),
        (2,'cushing_seasonal_pct',cushing,'W_EPC0_SAX_YCUOK_MBBL',[]),(4,'gasoline_stocks_seasonal_pct',gas,'MGTSTUS1',[]),(5,'distillate_stocks_seasonal_pct',dist,'MDISTUS1',[])]:
        mean,count=seasonal(s,breaks);quality[name+'_prior_count']=count
        register(number,name,ratio_change(s,mean),'inventory','percent','100*(current/prior_same_calendar_month_5yr_mean-1)',sid,'>=3 valid compatible prior same-month observations; no zero denominator; current missing => missing; 2005 crude break excluded')
    rate=crude.diff()/GRID.days_in_month;rate.loc[pd.Period('2005-01')]=np.nan
    register(3,'crude_stock_build_mbd',rate,'inventory','million barrels/day','(stock(t)-stock(t-1))/calendar_days(t)','MCESTUS1; before2005 WCESTUS1','Adjacent valid months; transition January2005 suppressed; positive build; early weekly approximation flagged')
    demand=pd.read_csv(ROOT/'data/snapshots/demand_us.csv')
    mapping={'total_petroleum':'total','finished_motor_gasoline':'gasoline','distillate_fuel_oil':'distillate','kerosene_type_jet_fuel':'jet'}
    for measurement,short in mapping.items():
        d=demand[demand.measurement.eq(measurement)]
        if d.series_id.nunique()!=1 or not d.standardized_unit.eq('million_barrels/day').all():raise ValueError('Demand definition/units')
        s=calendar(unique_series(d,'period','standardized_value'));breaks=['2021-01'] if short=='total' else []
        if short=='total':
            mean,count=seasonal(s,breaks);quality['demand_total_seasonal_pct_prior_count']=count
            register(6,'demand_total_seasonal_pct',ratio_change(s,mean),'demand','percent','100*(current/prior_same_calendar_month_5yr_mean-1)',d.series_id.iloc[0],'At least3 compatible prior observations; January2021 methodology boundary excluded')
        register(7+list(mapping).index(measurement),'demand_'+short+'_yoy3_pct',yoy3(s,breaks),'demand','percent','100*(mean(t,t-1,t-2)/mean(t-12,t-13,t-14)-1)',d.series_id.iloc[0],'All six observations required; nonzero denominator; total windows crossing January2021 break suppressed')
    supply=pd.read_csv(RAW/'supply_members.csv',low_memory=False)
    if not supply.product_definition.eq('crude_plus_lease_condensate').all() or not supply.unit.eq('million_barrels_per_day').all() or not supply.source_geography_type.eq('Country').all():raise ValueError('Supply compatibility')
    members=supply.pivot(index='period',columns='country_id',values='production_mbd');members.index=pd.PeriodIndex(members.index,freq='M');members=members.reindex(GRID)
    for number,name,group in [(11,'north_america_production_change_mbd',['USA','CAN']),(12,'selected_exporter_production_change_mbd',['SAU','RUS','IRQ','ARE','KWT','IRN'])]:
        quality[name+'_members_observed']=members[group].notna().sum(axis=1)
        register(number,name,group_change(members[group]),'supply','million barrels/day','sum_group_mean(t,t-1,t-2)-sum_group_mean(t-3,t-4,t-5)',';'.join('INTL.57-1-'+c+'-TBPD.M' for c in group),'Every fixed group member required in all six months; no partial sum; selected exporter group is not global supply')
    ref=pd.read_csv(ROOT/'data/snapshots/refinery.csv')
    for number,measurement,name,unit in [(13,'crude_inputs_refiner_blender','refinery_crude_seasonal_pct','percent'),(14,'utilization','refinery_utilization_seasonal_pp','percentage points')]:
        d=ref[ref.measurement_id.eq(measurement)];s=calendar(unique_series(d,'observation_period','standardized_value'))
        mean,count=seasonal(s);quality[name+'_prior_count']=count
        value=ratio_change(s,mean) if number==13 else s-mean
        register(number,name,value,'refinery',unit,'100*(current/seasonal_mean-1)' if number==13 else 'reported_utilization(t)-seasonal_mean',d.source_series_id.iloc[0],'At least3 of preceding5 same-calendar-month observations; reported utilization retained; crude intake not gross inputs')
    st=steo();prod=st['STEO.PAPR_WORLD.M'];cons=st['STEO.PATC_WORLD.M'];bal=prod-cons
    register(15,'global_liquids_balance_mbd',bal,'balance_capacity','million barrels/day','world_total_liquids_production-world_total_liquids_consumption','STEO.PAPR_WORLD.M;STEO.PATC_WORLD.M','Both compatible global liquids historical estimates required; all forecast values excluded',kind='external')
    register(16,'global_liquids_balance_3m_mbd',bal.rolling(3,min_periods=3).mean(),'balance_capacity','million barrels/day','mean(balance(t),balance(t-1),balance(t-2))','STEO.PAPR_WORLD.M;STEO.PATC_WORLD.M','Three consecutive valid historical balances',kind='external')
    register(17,'opec_spare_capacity_mbd',st['STEO.COPS_OPEC.M'],'balance_capacity','million barrels/day','published OPEC total spare crude production capacity','STEO.COPS_OPEC.M','Historical only; OPEC scope; revised definition December2025 documented; not global spare',kind='external')
    cpb_path=RAW/'cpb.xlsx';ip=pd.Series(np.nan,index=GRID)
    if cpb_path.exists():
        a=pd.read_excel(cpb_path,sheet_name='inpro_out',header=None)
        if 'excluding construction' not in str(a.iloc[1,1]):raise ValueError('CPB definition')
        rows=a[a[2].eq('ipz_w1_qnmi_sp')]
        if len(rows)!=1 or rows.iloc[0,1]!='World':raise ValueError('CPB world series identity')
        mask=a.iloc[3].astype(str).str.fullmatch(r'\d{4}m\d{2}')
        periods=pd.PeriodIndex(a.iloc[3][mask].str.replace('m','-'),freq='M')
        ip=calendar(pd.Series(pd.to_numeric(rows.iloc[0][mask],errors='raise').to_numpy(),index=periods))
    register(18,'world_ip_yoy3_pct',yoy3(ip),'activity_dollar','percent','100*(mean(IP(t:t-2))/mean(IP(t-12:t-14))-1)','CPB inpro_out/ipz_w1_qnmi_sp; world production-weighted SA IP excluding construction;2021=100','All six observations required; nonzero denominator; no fills before source start; revised seasonal adjustment uses source method',kind='external')
    dollar=pd.read_csv(RAW/'dollar_current.csv');dollar_index=calendar(pd.Series(pd.to_numeric(dollar.TWEXBGSMTH,errors='coerce').to_numpy(),index=pd.to_datetime(dollar.observation_date).dt.to_period('M')))
    register(19,'broad_dollar_month_change_pct',ratio_change(dollar_index,dollar_index.shift(1)),'activity_dollar','percent','100*(monthly_avg_broad_index(t)/monthly_avg_broad_index(t-1)-1)','Federal Reserve/FRED TWEXBGSMTH;goods and services broad nominal;Jan2006=100','Adjacent valid monthly averages; starts February2006; no splice to discontinued TWEXBMTH',kind='external')
    gpr=pd.read_excel(RAW/'gpr.xls');gpr.index=pd.to_datetime(gpr.month).dt.to_period('M')
    for number,column,name in [(20,'GPRT','geopolitical_threats_log1p'),(21,'GPRA','geopolitical_acts_log1p')]:
        s=calendar(gpr[column])
        if s.dropna().lt(0).any():raise ValueError('Negative GPR index')
        register(number,name,np.log1p(s),'geopolitics','log1p index','log(1+published_index)',column+';Caldara-Iacoviello current recent index;1985-2019=100','Source gaps remain missing; raw component saved; no event labels or direction assignment',kind='external')
        base[column+'_raw']=s
    base['world_ip_index_raw']=ip;base['broad_dollar_index_raw']=dollar_index
    base['global_liquids_production_raw']=prod;base['global_liquids_consumption_raw']=cons
    base['canonical_crude_stock_raw']=crude;base['gasoline_stock_raw']=gas;base['distillate_stock_raw']=dist
    base.to_csv(OUT/'all_source_context_and_features.csv',index_label='month')
    quality.to_csv(OUT/'feature_quality_flags.csv',index_label='month')
    matrix=original.copy()
    for name in derived+external:matrix[name]=base[name].reindex(matrix.index)
    matrix['wti_price']=monthly.reindex(matrix.index)
    history=monthly.reindex(GRID);change=history.diff()
    matrix['price_lag1']=history.shift(1).reindex(matrix.index)
    matrix['price_change']=change.reindex(matrix.index)
    matrix['price_change_lag1']=change.shift(1).reindex(matrix.index)
    matrix['price_change_lag2']=change.shift(2).reindex(matrix.index)
    assert matrix.wti_price.notna().all() and len(matrix)==318
    matrix.to_csv(OUT/'monthly_model_matrix.csv',index_label='month')
    for r in registry:
        s=matrix[r['feature']];r.update(first_numeric=str(s.first_valid_index()),last_numeric=str(s.last_valid_index()),numeric_months=int(s.count()),missing_months=int(s.isna().sum()),initial_training_numeric=int(s.loc[:'2015-12'].count()),validation_numeric=int(s.loc['2016-01':'2022-12'].count()))
    fm=pd.DataFrame(registry).sort_values('number');assert set(fm.number)==set(range(1,22))
    fm.to_csv(RESULTS/'tables/engineered_feature_manifest.csv',index=False)
    definitions={'seasonal_rule':'previous5 years same calendar month, >=3 valid compatible observations; exclude current/future','derived_physical_features':derived,'external_features':external,'features':registry}
    (ROOT/'config/derived_features.yaml').write_text(json.dumps(definitions,indent=2),encoding='utf-8')
    print('Built all 21 features and verified canonical target.',flush=True)
    return matrix,original,fm

if __name__=='__main__':build()
