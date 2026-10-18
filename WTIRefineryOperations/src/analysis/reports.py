"""Validation reports retain anomalies; derived measures require exact spacing."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import AutoMinorLocator
from src.collectors.store import ROOT,digest

def derived(df):
 result=[]
 keys=['measurement_id','geographic_id','frequency','capacity_basis','vintage_class']
 for _,g in df.groupby(keys,dropna=False):
  g=g.sort_values('observation_date').copy();dates=pd.to_datetime(g.observation_date)
  lags=[1,4] if g.frequency.iloc[0]=='weekly' and g.measurement_id.iloc[0]=='crude_inputs' else [1]
  if g.measurement_id.iloc[0] not in ['crude_inputs','utilization','operable_capacity','operable_capacity_stream']:continue
  if g.measurement_id.iloc[0]=='crude_inputs' and g.frequency.iloc[0]!='weekly':continue
  for lag in lags:
   delta=g.standardized_value-g.standardized_value.shift(lag)
   if g.frequency.iloc[0]=='weekly':valid=(dates-dates.shift(lag)).dt.days.eq(7*lag)&dates.diff().dt.days.eq(7).rolling(lag).sum().eq(lag)
   elif g.frequency.iloc[0]=='monthly':valid=(dates.dt.year*12+dates.dt.month).diff().eq(1)
   else:valid=dates.dt.year.diff().eq(1)
   h=g.copy();h['change_value']=delta.where(valid);h['change_units']='percentage points' if g.measurement_id.iloc[0]=='utilization' else 'million barrels/day';h['lag_observations']=lag;h['prior_raw_sha256']=g.raw_sha256.shift(lag);h['prior_observation_period']=g.observation_period.shift(lag);h['change_missing_reason']=np.where(valid,'','missing_or_nonconsecutive_prior_observation');result.append(h)
 return pd.concat(result,ignore_index=True)

def validate(df,check_raw=True):
 issues=[]
 def issue(check,severity,details):issues.append(dict(check=check,severity=severity,details=details))
 required=['source_series_id','geographic_id','measurement_id','observation_period','frequency','original_units','standardized_units','retrieved_at','report_vintage_id','raw_sha256','raw_file']
 for col in required:
  if df[col].isna().any() or df[col].astype(str).eq('').any():issue('required','error',col)
 keys=['measurement_id','geographic_id','observation_period','frequency','capacity_basis','vintage_class','report_vintage_id']
 if df.duplicated(keys).any():issue('duplicates','error',str(int(df.duplicated(keys).sum())))
 if check_raw:
  for path,sha in df[['raw_file','raw_sha256']].drop_duplicates().itertuples(index=False,name=None):
   if digest((ROOT/path).read_bytes())!=sha:issue('raw_integrity','error',path)
 for (m,geo,freq),g in df.groupby(['measurement_id','geographic_id','frequency']):
  g=g.sort_values('observation_date');d=pd.to_datetime(g.observation_date);v=g.standardized_value
  if freq=='weekly':
   missing=int(((d.diff().dt.days/7-1).clip(lower=0)).sum());bad=int((d.dt.dayofweek!=4).sum())
  elif freq=='monthly':missing=int(((d.dt.year*12+d.dt.month).diff()-1).clip(lower=0).sum());bad=int((d.dt.day!=1).sum())
  else:missing=int((d.dt.year.diff()-1).clip(lower=0).sum());bad=int(((d.dt.month!=1)|(d.dt.day!=1)).sum())
  if missing:issue('missing_intervals','review',f'{m}/{geo}/{freq}: {missing}')
  if bad:issue('period_convention','review',f'{m}/{geo}/{freq}: {bad}')
  anomaly=(v<0)|(v>100) if m=='utilization' else v<0
  if anomaly.any():issue('range','review',f'{m}/{geo}/{freq}: {int(anomaly.sum())}, retained')
  threshold=10 if m=='utilization' else (.05 if 'capacity' in m else .20)
  change=v.diff().abs() if m=='utilization' else v.pct_change(fill_method=None).abs()
  for idx in g.index[change>threshold]:issue('discontinuity','review',f'{m}/{geo}/{freq}/{g.loc[idx,"observation_period"]}')
 reconciliation=[]
 for (m,freq,basis),g in df.groupby(['measurement_id','frequency','capacity_basis'],dropna=False):
  if m=='utilization':continue
  p=g.pivot(index='observation_period',columns='geographic_id',values='standardized_value')
  cols=['PADD'+str(i) for i in range(1,6)]
  if not set(cols+['US']).issubset(p.columns):continue
  diff=p[cols].sum(axis=1,min_count=5)-p.US
  tolerance=.006 if freq!='annual' else .000006
  for period,val in diff.dropna().items():reconciliation.append(dict(measurement_id=m,frequency=freq,capacity_basis=basis,observation_period=period,regional_minus_national=val,material=abs(val)>tolerance))
 recon=pd.DataFrame(reconciliation);recon.to_csv(ROOT/'data/processed/reconciliation.csv',index=False)
 if len(recon) and recon.material.any():issue('regional_reconciliation','review',f'{int(recon.material.sum())} above displayed-rounding tolerance; see reconciliation.csv')
 utilization=[]
 for (geo,freq),g in df[df.frequency.isin(['weekly','monthly'])].groupby(['geographic_id','frequency']):
  p=g.pivot(index='observation_period',columns='measurement_id',values='standardized_value')
  if not {'gross_inputs','operable_capacity','utilization'}.issubset(p.columns):continue
  residual=p.gross_inputs/p.operable_capacity*100-p.utilization
  for period,val in residual.dropna().items():utilization.append(dict(geographic_id=geo,frequency=freq,observation_period=period,residual_percentage_points=val,material=abs(val)>.15))
 u=pd.DataFrame(utilization);u.to_csv(ROOT/'data/processed/utilization_consistency.csv',index=False)
 if len(u) and u.material.any():issue('utilization_consistency','review',f'{int(u.material.sum())} exceed 0.15 percentage points; inspect matched same-frequency denominators')
 pd.DataFrame(issues,columns=['check','severity','details']).to_csv(ROOT/'data/processed/validation_issues.csv',index=False)
 summary={'records':len(df),'series':df.source_series_id.nunique(),'errors':sum(x['severity']=='error' for x in issues),'review_flags':len(issues),'regional_comparisons':len(recon),'material_regional_differences':int(recon.material.sum()) if len(recon) else 0,'utilization_comparisons':len(u),'material_utilization_differences':int(u.material.sum()) if len(u) else 0,'null_values':int(df.standardized_value.isna().sum())}
 (ROOT/'notes/validation_summary.json').write_text(json.dumps(summary,indent=2))
 return summary

def outputs(df):
 df=df.sort_values(['source_series_id','observation_date']).copy()
 df['missing_interval_before']=False
 for _,g in df.groupby('source_series_id'):
  d=pd.to_datetime(g.observation_date)
  freq=g.frequency.iloc[0]
  consecutive=d.diff().dt.days.eq(7) if freq=='weekly' else ((d.dt.year*12+d.dt.month).diff().eq(1) if freq=='monthly' else d.dt.year.diff().eq(1))
  df.loc[g.index[1:],'missing_interval_before']=~consecutive.iloc[1:]
 df.to_csv(ROOT/'data/processed/latest_history.csv',index=False)
 df.groupby(['source_series_id','geographic_id','measurement_id','frequency','original_units']).agg(start=('observation_period','min'),end=('observation_period','max'),observations=('observation_period','size'),numeric_observations=('standardized_value','count')).reset_index().to_csv(ROOT/'data/processed/coverage.csv',index=False)
 changes=derived(df)
 for name,subset in [('crude_input_changes',changes[changes.measurement_id=='crude_inputs']),('utilization_changes',changes[changes.measurement_id=='utilization']),('capacity_changes',changes[changes.measurement_id.str.contains('capacity')])]:subset.to_csv(ROOT/f'data/processed/{name}.csv',index=False)
 summary=validate(df)
 plots=[('national_inputs',df[(df.geographic_id=='US')&df.measurement_id.isin(['crude_inputs','gross_inputs'])& (df.frequency=='weekly')],'Weekly national refinery inputs','million barrels/day','measurement_id'),('utilization',df[(df.measurement_id=='utilization')&(df.frequency=='weekly')],'Weekly published operable utilization','percent','geographic_name'),('regional_crude_inputs',df[(df.measurement_id=='crude_inputs')&(df.frequency=='weekly')&(df.geographic_id!='US')],'Weekly PADD crude inputs','million barrels/day','geographic_name'),('capacity',df[(df.measurement_id=='operable_capacity')&(df.frequency=='annual')],'January 1 operable calendar-day capacity','million barrels/day','geographic_name')]
 for name,g,title,unit,group in plots:
  fig,ax=plt.subplots(figsize=(13,6))
  for label,h in g.groupby(group):
   h=h.sort_values('observation_date');ax.plot(pd.to_datetime(h.observation_date),h.standardized_value,label=label,linewidth=2.2 if label in ['Midwest','Gulf Coast'] else 1.1)
  ax.set(title=title,ylabel=unit,xlabel='Observation date (release dates differ)');ax.legend(ncol=3);ax.yaxis.set_minor_locator(AutoMinorLocator());ax.minorticks_on();ax.grid(which='major',alpha=.35);ax.grid(which='minor',alpha=.12);fig.tight_layout();fig.savefig(ROOT/f'charts/{name}.png',dpi=150);plt.close(fig)
 return summary
