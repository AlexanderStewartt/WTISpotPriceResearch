import pandas as pd
def derive(d):
    """Vectorized within a comparable series; no time-gap or break bridging."""
    outputs=[]
    keys=['source','series_id','geography_id','frequency','definition','standardized_unit']
    for _,g in d.groupby(keys,dropna=False):
        g=g.sort_values('period').reset_index(drop=True)
        if g.standardized_value.notna().sum()==0: continue
        date=pd.to_datetime(g.period,format='mixed')
        weekly=g.frequency.iloc[0]=='W'
        ordinal=date.astype('int64')//(86400*10**9) if weekly else date.dt.year*12+date.dt.month
        distance=7 if weekly else 1
        valid_spacing=ordinal.diff().eq(distance)
        values=pd.to_numeric(g.standardized_value,errors='raise')
        breaks=g.methodology_change_flag.fillna(False).astype(bool)
        adjacent=values.diff().where(valid_spacing & ~breaks & ~breaks.shift(1,fill_value=False))
        segment=breaks.astype(int).cumsum()
        prior_key=ordinal-(364 if weekly else 12)
        value_lookup=pd.Series(values.to_numpy(),index=ordinal)
        segment_lookup=pd.Series(segment.to_numpy(),index=ordinal)
        break_lookup=pd.Series(breaks.to_numpy(),index=ordinal)
        prior_value=prior_key.map(value_lookup)
        comparable=prior_key.map(segment_lookup).eq(segment) & ~breaks & prior_key.map(break_lookup).eq(False)
        yoy=(values-prior_value).where(comparable)
        growth=(yoy/prior_value).where(prior_value.ne(0))
        rolling=values.rolling(4,min_periods=4).mean().where(valid_spacing.astype(int).rolling(3).sum().eq(3)&breaks.astype(int).rolling(4).sum().eq(0)) if weekly else float('nan')
        out=g[['source','series_id','geography_id','period','frequency','standardized_unit','vintage_id','raw_file','sha256']].rename(columns={'standardized_unit':'unit'}).copy()
        out['adjacent_change']=adjacent; out['yoy_change']=yoy; out['yoy_growth']=growth; out['trailing_four_week_average']=rolling; out['yoy_convention']='52_weeks' if weekly else 'same_calendar_month'
        outputs.append(out.loc[values.notna()])
    return pd.concat(outputs,ignore_index=True) if outputs else pd.DataFrame()
