"""Small verified release-date archive pilot, separate from revised histories."""
import csv,io,re,html,json
from urllib.parse import urljoin
import pandas as pd
from .store import ROOT
from .eia import REGIONS,DEFINITIONS
from src.cleaning.normalize import numeric

def release_date(text):
 plain=html.unescape(re.sub('<[^>]+>',' ',text));plain=re.sub(r'\s+',' ',plain)
 match=re.search(r'Release Date:\s*([A-Za-z]+ \d{1,2}, \d{4})',plain)
 if not match:raise ValueError('No explicit release date in report text')
 return pd.Timestamp(match.group(1)).strftime('%Y-%m-%d')

def pilot(store):
 base='https://www.eia.gov/petroleum/supply/weekly/archive/2025/2025_01_08/'
 b,page=store.get(base+'wpsr_2025_01_08.php');release=release_date(b.decode(errors='replace'))
 b,e=store.get(base+'csv/table2.csv');table=list(csv.reader(io.StringIO(b.decode('cp1252'))));table=[r for r in table if r]
 dates=[pd.to_datetime(table[0][i],format='%m/%d/%y').strftime('%Y-%m-%d') for i in [2,3,5,7]]
 rows=[];labels=['Crude Oil Inputs','Gross Inputs','Operable Capacity','Percent Utilization']
 for block,m in enumerate(['crude_inputs','gross_inputs','operable_capacity','utilization']):
  if table[1+block*6][1]!=labels[block]:raise ValueError('Archived table layout changed')
  for j,(gid,name,_) in enumerate(REGIONS):
   r=table[1+block*6+j]
   if j and f'(PADD {j})' not in r[1]:raise ValueError('Archive geography mismatch')
   for column,period in zip([2,3,5,7],dates):
    val=numeric(r[column]);rows.append(dict(source='EIA',source_series_id='WPSR.Table2.'+m+'.'+gid,geographic_id=gid,geographic_name=name,geographic_level='national' if gid=='US' else 'PADD',measurement_id=m,measurement_definition=DEFINITIONS[m],frequency='weekly',observation_period=period,observation_date=period,original_value=r[column],original_units='percent' if m=='utilization' else 'thousand barrels/day',standardized_value=val if m=='utilization' else val/1000,standardized_units='percent' if m=='utilization' else 'million barrels/day',capacity_basis='calendar_day' if m=='operable_capacity' else '',observation_type='archived_weekly_estimate',retrieved_at=e['retrieved_at'],report_release_at=release,release_timestamp_precision='date',availability_date=release,report_vintage_id='WPSR:'+release,vintage_class='archived_report',raw_file=e['raw_file'],raw_sha256=e['sha256'],missingness_flag=False,methodology_change_flag='unassessed',methodology_review_status='not_exhaustively_reviewed'))
 df=pd.DataFrame(rows);df.to_csv(ROOT/'data/processed/archived_weekly_vintages.csv',index=False)
 reports=[]
 for url,year in [('https://www.eia.gov/petroleum/refinerycapacity/archive/2025/refcap2025.php',2025),('https://www.eia.gov/petroleum/refinerycapacity/index.php',2026)]:
  b,e=store.get(url);reports.append(dict(report='Refinery Capacity Report',capacity_as_of=f'{year}-01-01',release_date=release_date(b.decode(errors='replace')),precision='date',url=url,raw_file=e['raw_file'],sha256=e['sha256'],values_recovered=False))
 pd.DataFrame(reports).to_csv(ROOT/'data/processed/capacity_report_releases.csv',index=False)
 (ROOT/'notes/archive_pilot.md').write_text(f'''# Verified archive pilot

WPSR release {release}: 96 observations recovered from Table 2 CSV (four explicitly labeled weekly dates × four measurements × six geographies). Dates: {', '.join(dates)}. Selected original levels only, excluding difference/percent-change and four-week columns. Report text explicitly establishes release date; exact clock time is unknown. Release-page provenance: {page['raw_file']} / {page['sha256']}.

The release is date-only: safe intraday backtests wait until the following day unless an exact timestamp is independently verified. Comparative historical weeks in this report are report-vintage values, not proof of their original publication values. Never infer their availability from the observation period.

Capacity report pages explicitly verify 2025/2026 release dates; these are report metadata, not proof that the latest annual-history values equal those archived reports. No archived annual values or PSM vintage values have been recovered. Core annual DNAV series are structural latest histories. Never backfill release dates onto revised histories. Expand archived report value recovery next.
''',encoding='utf-8')
 print('Archived WPSR records:',len(df));print('Verified capacity release metadata:',len(reports))
