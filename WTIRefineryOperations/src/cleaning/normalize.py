"""Strict EIA workbook parser and portable long-format interface."""
import io,re
import pandas as pd
from src.collectors.store import ROOT
MISSING={'','--','-','NA','N/A','W','(s)','nan'}
def numeric(value):
 if pd.isna(value) or str(value).strip() in MISSING:return None
 return float(str(value).replace(',','').strip())
def conversion(label,measurement):
 lower=label.lower()
 if measurement=='utilization':
  if 'percent' not in lower:raise ValueError('Expected percent unit')
  return 1.,'percent','percent'
 if 'thousand barrels per day' in lower:return .001,'thousand barrels/day','million barrels/day'
 if 'thousand barrels per calendar day' in lower:return .001,'thousand barrels/calendar day','million barrels/day'
 if '(thousand barrels)' in lower:return .001,'thousand barrels/month','million barrels/day'
 if 'barrels per calendar day' in lower:return .000001,'barrels/calendar day','million barrels/day'
 if 'barrels per stream day' in lower:return .000001,'barrels/stream day','million barrels/day'
 raise ValueError('Unrecognized source units')
def parse_xls(b,s,e):
 x=pd.ExcelFile(io.BytesIO(b));a=pd.read_excel(x,'Data 1',header=None)
 if str(a.iloc[1,1]).strip()!=s['sourcekey']:raise ValueError('Sourcekey mismatch')
 label=str(a.iloc[2,1]);factor,units,std=conversion(label,s['measurement'])
 expected={'crude_inputs_refiner_blender':'Crude Oil','crude_inputs':'Crude Oil','gross_inputs':'Gross Input','utilization':'Utilization','operable_capacity':'Operable','operable_capacity_stream':'Operable'}[s['measurement']]
 if expected.lower() not in label.lower():raise ValueError('Measurement label mismatch')
 rows=[]
 for period,value in a.iloc[3:,:2].itertuples(index=False,name=None):
  if pd.isna(period):continue
  if s['frequency']=='annual':year=pd.Timestamp(period).year if not isinstance(period,(int,float)) else int(period);date=pd.Timestamp(year=year,month=1,day=1);obs=str(year)
  else:
   date=pd.Timestamp(period);date=date.replace(day=1) if s['frequency']=='monthly' else date;obs=date.strftime('%Y-%m' if s['frequency']=='monthly' else '%Y-%m-%d')
  val=numeric(value)
  row_factor=factor/date.days_in_month if units=='thousand barrels/month' else factor
  rows.append(dict(source='EIA',source_series_id=s['series_id'],geographic_id=s['geographic_id'],geographic_name=s['geographic_name'],geographic_level=s['geographic_level'],measurement_id=s['measurement'],measurement_definition=s['definition'],observation_period=obs,observation_date=date.strftime('%Y-%m-%d'),frequency=s['frequency'],source_period_label=str(period),original_value='' if pd.isna(value) else str(value),original_units=units,standardized_value=None if val is None else val*row_factor,standardized_units=std,capacity_basis=s['capacity_basis'],observation_type='weekly_estimate' if s['frequency']=='weekly' else 'reported_latest_revised',retrieved_at=e['retrieved_at'],report_release_at=None,release_timestamp_precision='unknown',availability_date=None,report_vintage_id='snapshot:'+e['sha256'][:16],vintage_class=s.get('vintage_class','latest_history'),raw_file=e['raw_file'],raw_sha256=e['sha256'],missingness_flag=val is None,methodology_change_flag='unassessed',methodology_review_status='not_exhaustively_reviewed',source_label=label))
 return pd.DataFrame(rows)
def available_before(row,prediction_date):
 """Unknown publication dates are unavailable, date-only releases require next day."""
 r=row.get('report_release_at')
 if not r or pd.isna(r):return False
 date=pd.Timestamp(r)
 if row.get('release_timestamp_precision')=='date':date=date.normalize()+pd.Timedelta(days=1)
 return date<pd.Timestamp(prediction_date)
