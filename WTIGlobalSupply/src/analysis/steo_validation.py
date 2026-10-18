"""Independent printed-table pilot gate and output checks; no live HTTP."""
import calendar
import json
import re
import numpy as np
import pandas as pd
import pymupdf
from src.collectors.common import ROOT
from src.collectors.steo import OUT
from src.cleaning.steo import extract

def pilot_check(run):
    checks=[]
    cases=[('papr_world','Table 3a.','Total World',3),('coprpus','Table 4a.','Domestic Production',3),
           ('papr_ca','Table 3b.','Canada',3),('copr_sa','Table 3c.','Saudi Arabia',1)]
    for release in run['releases']:
        refs={a['artifact_kind']:a for a in run['artifacts'] if a['release_id']==release['release_id']}
        rows,_=extract(release,refs);frame=pd.DataFrame(rows)
        with pymupdf.open(ROOT/refs['pdf']['raw_path']) as doc:
            for code,title,label,years in cases:
                page=next(p for p in doc if title in p.get_text() and p.search_for(label))
                rect=page.search_for(label)[0]
                words=sorted([w for w in page.get_text('words') if abs(w[1]-rect.y0)<2 and w[0]>rect.x1 and re.fullmatch(r'\d+\.\d+|-',w[4])],key=lambda w:w[0])
                tokens=[w[4] for w in words][-3:]
                if len(tokens)!=3:raise ValueError('Pilot PDF annual columns not established')
                for j in range(years):
                    year=2023+j
                    values=frame[frame.source_series_id.eq('STEO:'+code+':M') & frame.target_period.str.startswith(str(year))]
                    if len(values)!=12 or values.value_mbd.isna().any():raise ValueError('Pilot monthly values incomplete')
                    weights=[calendar.monthrange(year,int(m[-2:]))[1] for m in values.target_period]
                    mean=float(np.average(values.value_mbd,weights=weights));printed=float(tokens[j])
                    checks.append(dict(issue_period=release['issue_period'],source_series_id=code,target_year=year,
                        monthly_day_weighted_average=mean,pdf_annual_value=printed,absolute_error=abs(mean-printed),
                        passed=bool(abs(mean-printed)<=0.00501),pdf_page=page.number+1,pdf_sha256=refs['pdf']['sha256']))
                if code=='copr_sa' and tokens[1:]!=['-','-']:raise ValueError('OPEC individual forecast withholding changed')
    if len(checks)!=30 or not all(c['passed'] for c in checks):raise ValueError('Pilot independent PDF comparison failed')
    (OUT/'pilot_pdf_checks.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    return {'printed_pdf_checks':len(checks),'all_passed':True}

def validate_outputs(destination=OUT):
    results={}
    for name,kind in [('reported_estimates','reported_historical_estimate'),('published_forecasts','agency_supply_forecast'),('unavailable_or_unclassified',None)]:
        total=0;numeric=0
        for f in pd.read_csv(destination/(name+'.csv'),chunksize=50000,keep_default_na=False,dtype=str):
            values=pd.to_numeric(f.value_mbd.where(f.value_mbd.ne(''),np.nan),errors='raise')
            if (values.dropna()<0).any():raise ValueError('Negative supply')
            if f.duplicated(['release_id','source_series_id','target_period']).any():raise ValueError('Duplicate observation key')
            for col in ['release_id','source_series_id','target_period','retrieved_at','raw_sha256','product_definition','unit']:
                if f[col].eq('').any():raise ValueError('Required provenance missing')
            if kind and not f.observation_type.eq(kind).all():raise ValueError('Observation type mixed')
            if not f.frequency.eq('monthly').all() or not f.unit.eq('million_barrels_per_day').all():raise ValueError('Unexpected frequency or units')
            if kind=='reported_historical_estimate' and not f.target_period.lt(f.issue_period).all():raise ValueError('Forward estimate contamination')
            if kind=='agency_supply_forecast' and not f.target_period.ge(f.issue_period).all():raise ValueError('Past forecast contamination')
            total+=len(f);numeric+=int(values.notna().sum())
        results[name]={'rows':total,'numeric_rows':numeric}
    r=pd.read_csv(destination/'forecast_revisions.csv')
    if not r.empty:
        if not r.consecutive_monthly_issues.all() or not r.comparable_definition.all() or not r.availability_order_verified.all():raise ValueError('Invalid revision pair')
        if not np.allclose(r.revision_mbd,r.value_mbd-r.previous_value_mbd):raise ValueError('Revision arithmetic failed')
    results['revision_pairs_checked']=len(r)
    (destination/'automated_checks.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    return results

def check_world_total_rows(run):
    checks=[]
    for issue in ['2024-05','2024-06','2026-10']:
        release=next((r for r in run['releases'] if r['issue_period']==issue),None)
        if release is None:continue
        refs={a['artifact_kind']:a for a in run['artifacts'] if a['release_id']==release['release_id']}
        rows,_=extract(release,refs);f=pd.DataFrame(rows);f=f[f.source_series_id.eq('STEO:papr_world:M')]
        if not f[f.target_period.ge(issue)].observation_type.eq('agency_supply_forecast').all():raise ValueError('Bold total incorrectly quarantined')
        with pymupdf.open(ROOT/refs['pdf']['raw_path']) as doc:
            page=next(p for p in doc if 'Table 3a.' in p.get_text() and p.search_for('World total'))
            rect=page.search_for('World total')[0]
            words=sorted([w for w in page.get_text('words') if abs(w[1]-rect.y0)<2 and w[0]>rect.x1 and re.fullmatch(r'\d+\.\d+|-',w[4])],key=lambda w:w[0])
            annual=[w[4] for w in words][-3:]
            if len(annual)!=3:raise ValueError('World annual PDF columns missing')
            for offset,printed in enumerate(annual):
                year=int(issue[:4])-1+offset;v=f[f.target_period.str.startswith(str(year))]
                mean=float(np.average(v.value_mbd,weights=[calendar.monthrange(year,int(m[-2:]))[1] for m in v.target_period]))
                passed=abs(mean-float(printed))<=0.00501
                if not passed:raise ValueError('New-format world PDF verification failed')
                checks.append(dict(issue_period=issue,target_year=year,pdf_value=float(printed),monthly_average=mean,passed=bool(passed),raw_sha256=refs['pdf']['sha256']))
    (OUT/'world_total_pdf_checks.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    return checks
