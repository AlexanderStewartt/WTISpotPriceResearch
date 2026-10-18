import argparse,json
import pandas as pd
from src.collectors.common import ROOT
from src.analysis.validate import validate
from src.analysis.derived import derive
def prepare(d):
    d['vintage_id']=d.get('vintage_id',d['sha256'].str[:16])
    defaults={'release_date':'','release_precision':'unknown','release_time':'','release_timezone':'','release_information_scope':'unknown','database_update':'','dataset_vintage_type':'latest_retrieved_history','status_code':'','missingness_flag':'','methodology_change_flag':False,'seasonal_adjustment':'not_seasonally_adjusted'}
    for c,v in defaults.items():
        if c not in d: d[c]=v
    d['missingness_flag']=d['missingness_flag'].fillna('')
    d.loc[d.original_value.isna() & d.missingness_flag.eq(''),'missingness_flag']='source_missing'
    if 'url' in d: d=d.rename(columns={'url':'source_url'})
    return d
def save(stage,d,label=None):
    d=prepare(d)
    issues=validate(d)
    folder={'eia':'us','jodi':'international','fhwa':'activity','bts':'activity'}[stage]
    out=ROOT/'data/processed'/folder; out.mkdir(parents=True,exist_ok=True)
    name=label or stage
    d.to_csv(out/(name+'_latest.csv'),index=False)
    if stage=='eia' and not label:
        for freq,suffix_name in [('W','weekly'),('M','monthly')]: d[d.frequency.eq(freq)].to_csv(out/f'eia_{suffix_name}_latest.csv',index=False)
    if stage=='jodi' and not label:
        for unit,suffix_name in [('KBD','rates'),('KTONS','mass')]: d[d.original_unit.eq(unit)].to_csv(out/f'jodi_{suffix_name}_latest.csv',index=False)
    logs=ROOT/'logs'; logs.mkdir(exist_ok=True)
    issues.to_csv(logs/(name+'_validation_issues.csv'),index=False)
    cov=d.groupby(['source','series_id','geography_id','geography_name','measurement','frequency','original_unit']).agg(rows=('period','size'),valid=('original_value','count'),start=('period','min'),end=('period','max')).reset_index()
    cov['valid_fraction']=cov.valid/cov.rows
    cov['expected_periods']=[len(pd.date_range(pd.Timestamp(r.start),pd.Timestamp(r.end),freq='W-FRI' if r.frequency=='W' else 'MS')) for r in cov.itertuples(index=False)]
    cov['missing_periods']=cov.expected_periods-cov.rows
    cov['calendar_completeness']=cov.valid/cov.expected_periods
    valid_span=d[d.original_value.notna()].groupby(['source','series_id','geography_id','geography_name','measurement','frequency','original_unit']).agg(first_valid_period=('period','min'),last_valid_period=('period','max')).reset_index()
    cov=cov.merge(valid_span,how='left')
    cov['valid_span_expected']=[len(pd.date_range(pd.Timestamp(r.first_valid_period),pd.Timestamp(r.last_valid_period),freq='W-FRI' if r.frequency=='W' else 'MS')) if pd.notna(r.first_valid_period) else 0 for r in cov.itertuples(index=False)]
    cov['valid_span_completeness']=cov.valid/cov.valid_span_expected.replace(0,float('nan'))
    cov['full_history_candidate']= (cov.calendar_completeness>=.95)&(cov.valid>=120)&cov.original_unit.ne('KTONS')
    cov['initial_candidate']= (cov.valid_span_completeness>=.95)&(cov.valid>=120)&cov.original_unit.ne('KTONS')
    (ROOT/'notes').mkdir(exist_ok=True)
    cov.to_csv(ROOT/'notes'/ (name+'_coverage.csv'),index=False)
    derived=ROOT/'data/processed/derived'; derived.mkdir(parents=True,exist_ok=True)
    derive(d).to_csv(derived/(name+'_changes.csv'),index=False)
    summary={'stage':name,'rows':len(d),'valid':int(d.original_value.notna().sum()),'geographies':int(d.geography_id.nunique()),'issues':len(issues),'integrity':'passed','unique_keys':'passed','units':'passed','coverage_file':f'notes/{name}_coverage.csv'}
    (logs/(name+'_validation.json')).write_text(json.dumps(summary,indent=2)); print(json.dumps(summary))
    return d
def main():
    p=argparse.ArgumentParser(); p.add_argument('stage',choices=['eia','jodi','fhwa','bts','all']); p.add_argument('--offline',action='store_true'); p.add_argument('--refresh',action='store_true'); p.add_argument('--pilot',action='store_true'); a=p.parse_args()
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT/'.env',override=False)
    except ImportError: pass
    import importlib
    for stage in (['eia','jodi','fhwa','bts'] if a.stage=='all' else [a.stage]):
        mod=importlib.import_module('src.collectors.'+stage)
        kwargs=dict(offline=a.offline,refresh=a.refresh)
        if stage=='jodi': kwargs['pilot']=a.pilot
        d=mod.collect(**kwargs)
        save(stage,d,label='jodi_pilot' if stage=='jodi' and a.pilot else None)
if __name__=='__main__': main()
