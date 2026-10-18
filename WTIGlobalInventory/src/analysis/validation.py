import pandas as pd

def validate(df):
    required=['source','series_id','geography_id','observation_period','frequency','original_units','retrieved_at','vintage_id','raw_file','raw_sha256']
    errors=[]
    for col in required:
        if df[col].isna().any() or df[col].eq('').any(): errors.append('Missing required '+col)
    if df.duplicated(['source','series_id','observation_period','vintage_id']).any(): errors.append('Duplicate record')
    if not df.original_units.isin(['thousand barrels','million barrels']).all(): errors.append('Unexpected units')
    values=pd.to_numeric(df.original_value,errors='coerce')
    expected=values.where(df.original_units.eq('million barrels'), values/1000)
    if ((expected-df.inventory_million_barrels).abs()>1e-9).any(): errors.append('Conversion mismatch')
    if (df.inventory_million_barrels < 0).any(): errors.append('Negative stock')
    missing_numeric=values.isna() & ~df.original_value.astype(str).str.strip().isin(['nan','-','--','NA','W',''])
    if missing_numeric.any(): errors.append('Unrecognized numeric token')
    if (pd.to_datetime(df.observation_period)>pd.to_datetime(df.retrieved_at,utc=True).dt.tz_localize(None)).any(): errors.append('Observation after retrieval')
    if errors: raise ValueError('; '.join(errors))
    warnings=[]
    for (sid,vid), group in df.groupby(['series_id','vintage_id']):
        g=group.sort_values('observation_period')
        days=pd.to_datetime(g.observation_period).diff().dt.days
        for idx in g.index[days.notna() & days.ne(7)]:
            warnings.append(dict(series_id=sid,vintage_id=vid,period=g.loc[idx,'observation_period'],issue='non_7_day_interval',detail=float(days.loc[idx])))
        for idx in g.index[pd.to_datetime(g.observation_period).dt.dayofweek.ne(4)]:
            warnings.append(dict(series_id=sid,vintage_id=vid,period=g.loc[idx,'observation_period'],issue='non_friday_observation',detail=0))
        for idx in g.index[g.inventory_million_barrels.diff().abs()>20]:
            warnings.append(dict(series_id=sid,vintage_id=vid,period=g.loc[idx,'observation_period'],issue='change_over_20_million_barrels',detail=float(g.inventory_million_barrels.diff().loc[idx])))
        for idx in g.index[g.inventory_million_barrels>1000]:
            warnings.append(dict(series_id=sid,vintage_id=vid,period=g.loc[idx,'observation_period'],issue='stock_over_1000_million_barrels',detail=float(g.loc[idx,'inventory_million_barrels'])))
    if errors: raise ValueError('; '.join(errors))
    return dict(errors=errors, warnings=warnings, rows=len(df), missing_values=int(df.inventory_million_barrels.isna().sum()))

def changes(df):
    parts=[]
    for sid,g in df.groupby('series_id'):
        g=g.sort_values('observation_period').copy()
        dates=pd.to_datetime(g.observation_period)
        intervals=dates.diff().dt.days
        g['previous_observation_period']=g.observation_period.shift()
        g['interval_days']=intervals
        g['consecutive_change_million_barrels']=g.inventory_million_barrels.diff().where(intervals.eq(7))
        valid=intervals.eq(7).rolling(4,min_periods=4).sum().eq(4) & g.inventory_million_barrels.notna().rolling(5,min_periods=5).sum().eq(5)
        g['four_week_change_million_barrels']=g.inventory_million_barrels.diff(4).where(valid)
        g['change_flag']=intervals.map(lambda d: 'first_observation' if pd.isna(d) else ('gap_or_unusual_spacing' if d!=7 else ''))
        parts.append(g)
    return pd.concat(parts,ignore_index=True)
