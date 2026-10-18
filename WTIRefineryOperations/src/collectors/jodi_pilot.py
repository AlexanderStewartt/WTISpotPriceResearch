"""Small sampled-year refinery-intake assessment, never a global aggregate."""
import argparse,io,json
from urllib.parse import urljoin
import pandas as pd
from bs4 import BeautifulSoup
from .store import ROOT,Store,digest

OUT=ROOT/'data/processed/jodi_pilot'
FOCUS={'CN':'China','IN':'India','JP':'Japan','KR':'South Korea','CA':'Canada','DE':'Germany','FR':'France','GB':'United Kingdom','IT':'Italy','ES':'Spain','NL':'Netherlands','BE':'Belgium'}
PRODUCTS={'CRUDEOIL':'Crude oil including lease condensate, excluding NGL; country deviations require metadata review.','NGL':'Natural gas liquids.','OTHERCRUDE':'Refinery feedstocks, additives/oxygenates and other hydrocarbons.','TOTCRUDE':'Total primary liquids: crude oil plus NGL plus other; not EIA gross atmospheric distillation inputs.'}
UNITS={'KBD':'thousand barrels/day','KBBL':'thousand barrels/month','KL':'thousand kilolitres/month','KTONS':'thousand metric tons/month','CONVBBL':'barrels per thousand metric tons (published conversion factor)'}
ASSESSMENTS={'1':'reasonable_comparability','2':'consult_metadata_use_with_caution','3':'not_assessed','4':'under_verification'}
SOURCES=['https://www.jodidata.org/oil/database/data-downloads.aspx','https://www.jodidata.org/_resources/files/downloads/oil-data/jodi-oil-wdb-item-names-ver2017.pdf','https://www.jodidata.org/_resources/files/downloads/oil-data/jodi-oil-country-note.xlsx','https://www.jodidata.org/oil/support/user-guide/assessments.aspx','https://www.jodidata.org/oil/support/user-guide/data-available-in-the-jodi-oil-world-database.aspx','https://www.jodidata.org/oil/support/update-calendar.aspx']

def number(token):
    if token in ['-','..','x','', 'NA','N/A']:return None
    return float(token)

def parse(b,e):
    d=pd.read_csv(io.BytesIO(b),dtype=str,keep_default_na=False)
    required=['REF_AREA','TIME_PERIOD','ENERGY_PRODUCT','FLOW_BREAKDOWN','UNIT_MEASURE','OBS_VALUE','ASSESSMENT_CODE']
    if list(d.columns)!=required:raise ValueError('Unexpected JODI schema')
    d=d[d.FLOW_BREAKDOWN.eq('REFINOBS')].copy()
    d=d[(d.REF_AREA.isin(FOCUS)) | (d.UNIT_MEASURE.eq('KBD') & d.ENERGY_PRODUCT.isin(['CRUDEOIL','TOTCRUDE']))].copy()
    if not d.ENERGY_PRODUCT.isin(PRODUCTS).all() or not d.UNIT_MEASURE.isin(UNITS).all():raise ValueError('Unknown product or unit')
    if not d.ASSESSMENT_CODE.isin(ASSESSMENTS).all():raise ValueError('Unknown assessment code')
    dates=pd.to_datetime(d.TIME_PERIOD,format='%Y-%m',errors='raise')
    values=d.OBS_VALUE.map(number)
    if d.duplicated(required[:5]).any():raise ValueError('Duplicate JODI records')
    d['source']='JODI-Oil';d['source_series_id']=d.REF_AREA+'.'+d.ENERGY_PRODUCT+'.REFINOBS.'+d.UNIT_MEASURE
    d['geographic_id']='ISO2:'+d.REF_AREA;d['geographic_name']=d.REF_AREA.map(FOCUS).fillna(d.REF_AREA);d['geographic_level']='country';d['frequency']='monthly'
    d['measurement_id']='jodi_refinery_intake_'+d.ENERGY_PRODUCT.str.lower();d['measurement_definition']=d.ENERGY_PRODUCT.map(PRODUCTS)+' Observed refinery throughputs per JODI definition; country source methods may differ.'
    d['observation_period']=d.TIME_PERIOD;d['observation_date']=dates.dt.strftime('%Y-%m-%d');d['original_value']=d.OBS_VALUE;d['original_units']=d.UNIT_MEASURE.map(UNITS)
    d['standardized_value']=values;d['standardized_units']=d.original_units
    kb=d.UNIT_MEASURE.eq('KBD');bb=d.UNIT_MEASURE.eq('KBBL')
    d.loc[kb,'standardized_value']=values[kb]/1000;d.loc[bb,'standardized_value']=values[bb]/dates[bb].dt.days_in_month/1000
    d.loc[kb|bb,'standardized_units']='million barrels/day'
    d['value_role']=d.UNIT_MEASURE.map(lambda u:'conversion_factor' if u=='CONVBBL' else 'intake_observation')
    d['assessment_label']=d.ASSESSMENT_CODE.map(ASSESSMENTS);d['missingness_flag']=values.isna();d['missing_token']=d.OBS_VALUE.where(values.isna(),'')
    d['country_definition_flag']=d.REF_AREA.map(lambda c:'supply_balance_derived_not_refinery_survey; Jan-Feb disaggregation since 2015' if c=='CN' else 'country_metadata_review_required')
    d['observation_type']='latest_revised_country_reported_or_derived';d['pilot_status']='assessment_only_sampled_years_not_full_history'
    d['retrieved_at']=e['retrieved_at'];d['report_release_at']='';d['availability_date']='';d['release_timestamp_precision']='unknown';d['vintage_class']='latest_history';d['report_vintage_id']='JODI:snapshot:'+e['sha256'][:16];d['source_url']=e['url'];d['raw_file']=e['raw_file'];d['raw_sha256']=e['sha256']
    return d

def validate(d):
    if d.duplicated(['source_series_id','observation_period','report_vintage_id']).any():raise ValueError('Pilot duplicates')
    for path,sha in d[['raw_file','raw_sha256']].drop_duplicates().itertuples(index=False,name=None):
        if digest((ROOT/path).read_bytes())!=sha:raise ValueError('JODI raw checksum mismatch')
    p=d[d.UNIT_MEASURE.isin(['KBD','KBBL'])].pivot(index=['REF_AREA','TIME_PERIOD','ENERGY_PRODUCT'],columns='UNIT_MEASURE',values='standardized_value')
    residual=(p.KBD-p.KBBL).dropna()
    summary=dict(rows=len(d),countries=d.REF_AREA.nunique(),sampled_years=sorted(d.TIME_PERIOD.str[:4].unique()),intake_rows=int(d.value_role.eq('intake_observation').sum()),conversion_factor_rows=int(d.value_role.eq('conversion_factor').sum()),missing_or_uninterpreted_tokens=int(d.missingness_flag.sum()),volume_rate_comparisons=len(residual),volume_rate_flags_above_000001_mbpd=int(residual.abs().gt(.000001).sum()),max_volume_rate_difference_mbpd=float(residual.abs().max()),historical_release_dates_verified=0)
    return summary

def build(entries,metadata):
    OUT.mkdir(parents=True,exist_ok=True);frames=[]
    for e in entries:
        b=(ROOT/e['raw_file']).read_bytes()
        if digest(b)!=e['sha256']:raise ValueError('JODI checksum mismatch')
        frames.append(parse(b,e))
    d=pd.concat(frames,ignore_index=True).sort_values(['source_series_id','observation_period']);summary=validate(d)
    d.to_csv(OUT/'refinery_intake_sample.csv',index=False)
    daily=d[d.UNIT_MEASURE.eq('KBD')].copy()
    daily.groupby(['REF_AREA','ENERGY_PRODUCT',daily.TIME_PERIOD.str[:4].rename('sample_year')]).agg(start=('observation_period','min'),end=('observation_period','max'),rows=('original_value','size'),numeric_observations=('standardized_value','count'),assessment_codes=('ASSESSMENT_CODE',lambda x:','.join(sorted(set(x))))).reset_index().to_csv(OUT/'coverage_by_sample_year.csv',index=False)
    e=next(e for e in metadata if 'country-note.xlsx' in e['url']);b=(ROOT/e['raw_file']).read_bytes()
    if digest(b)!=e['sha256']:raise ValueError('Country metadata checksum')
    x=pd.ExcelFile(io.BytesIO(b));notes=pd.concat([pd.read_excel(x,n) for n in x.sheet_names if n!='Country names'],ignore_index=True)
    notes=notes[notes.COUNTRY.isin(FOCUS)].copy();notes['raw_file']=e['raw_file'];notes['raw_sha256']=e['sha256'];notes['source_url']=e['url'];notes.to_csv(OUT/'focus_country_metadata.csv',index=False)
    (ROOT/'notes/jodi_pilot_validation.json').write_text(json.dumps(summary,indent=2));return summary

def collect(refresh=False):
    store=Store(refresh,namespace='jodi_pilot');metadata=[]
    for url in SOURCES:
        b,e=store.get(url);metadata.append(e)
    page=(ROOT/metadata[0]['raw_file']).read_bytes();links=[urljoin(SOURCES[0],a['href']) for a in BeautifulSoup(page,'html.parser').select('a[href]')]
    entries=[]
    for year in [2002,2025,2026]:
        urls=[u for u in links if '/annual-csv/primary/' in u and (u.endswith(f'/{year}.csv') or u.endswith(f'/primaryyear{year}.csv'))]
        if len(urls)!=1:raise ValueError('JODI official annual download link unavailable')
        b,e=store.get(urls[0]);entries.append(e)
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'collection_index.json').write_text(json.dumps(dict(data=entries,metadata=metadata),indent=2));print(json.dumps(build(entries,metadata),indent=2))

def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['collect','rebuild','validate']);p.add_argument('--refresh',action='store_true');a=p.parse_args()
    if a.command=='collect':collect(a.refresh)
    elif a.command=='rebuild':
        i=json.loads((OUT/'collection_index.json').read_text());print(json.dumps(build(i['data'],i['metadata']),indent=2))
    else:
        d=pd.read_csv(OUT/'refinery_intake_sample.csv',dtype={'REF_AREA':str,'TIME_PERIOD':str,'ENERGY_PRODUCT':str},keep_default_na=False)
        d['standardized_value']=pd.to_numeric(d.standardized_value,errors='raise').astype(float) if not d.standardized_value.eq('').any() else pd.to_numeric(d.standardized_value.replace('',None),errors='raise')
        print(json.dumps(validate(d),indent=2))
if __name__=='__main__':main()
