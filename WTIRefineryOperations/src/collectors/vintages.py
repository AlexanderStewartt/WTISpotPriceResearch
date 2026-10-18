"""Official refinery report archives; independent of latest revised histories.

URL dates are discovery filters only. Availability always requires report text.
"""
import argparse, csv, io, json, re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import pandas as pd
from .store import ROOT, Store, digest
from .eia import REGIONS, DEFINITIONS
from src.cleaning.normalize import numeric

OUT=ROOT/'data/processed/vintages'
MONTHS='January February March April May June July August September October November December'.split()

def archive_numeric(value):
    # EIA archived CSV no-data glyph; not a zero or numeric estimate.
    if str(value).strip() in {'\ufffd','\u2014','\u2013'}:return None
    return numeric(value)

def page_release(text):
    # EIA pages contain large navigation trees. Parse the explicit release
    # fragment rather than rebuilding the entire page for every validation.
    labels=list(re.finditer(r'Release Date:|Released:',text))
    fragment=' '.join(text[max(0,m.start()-30):m.end()+180] for m in labels) if labels else text
    plain=BeautifulSoup(fragment,'html.parser').get_text(' ',strip=True)
    plain=re.sub(r'\s+',' ',plain)
    m=re.search(r'(?<!Next )(?<!next )(?:Release Date:|Released:)\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4})',plain)
    if not m:raise ValueError('No explicit report release date')
    date=pd.Timestamp(m.group(1)).strftime('%Y-%m-%d')
    return date,m.group(0)

def base_row(report,e,gid,name,m,period,value,units,role):
    val=archive_numeric(value)
    frequency='weekly' if report['report_type']=='WPSR' else 'monthly'
    date=pd.Timestamp(period)
    factor=1 if m=='utilization' else .001
    if units=='thousand barrels/month':factor/=date.days_in_month
    return dict(source='EIA',source_series_id=f"{report['report_type']}.{m}.{gid}",geographic_id=gid,geographic_name=name,geographic_level='national' if gid=='US' else 'PADD',measurement_id=m,measurement_definition=DEFINITIONS[m],frequency=frequency,observation_period=period,observation_date=date.strftime('%Y-%m-%d'),original_value=value,original_units=units,standardized_value=None if val is None else val*factor,standardized_units='percent' if m=='utilization' else 'million barrels/day',capacity_basis='calendar_day' if m=='operable_capacity' else '',observation_type='archived_weekly_estimate' if frequency=='weekly' else 'archived_monthly_reported',retrieved_at=e['retrieved_at'],report_release_at=report['report_release_at'],release_timestamp_precision='date',release_time='',release_timezone='',availability_date=report['report_release_at'],release_date_evidence=report['release_date_evidence'],release_evidence_raw_file=report['release_evidence_raw_file'],release_evidence_sha256=report['release_evidence_sha256'],report_id=report['report_id'],report_vintage_id=report['report_vintage_id'],vintage_class='archived_report',raw_file=e['raw_file'],raw_sha256=e['sha256'],source_url=e['url'],period_role=role,missingness_flag=val is None,methodology_change_flag='unassessed',methodology_review_status='not_exhaustively_reviewed')

def parse_weekly(b,report,e):
    table=[r for r in csv.reader(io.StringIO(b.decode('cp1252'))) if r]
    if table[0][:2]!=['STUB_1','STUB_2']:raise ValueError('Unsupported weekly header')
    columns=[2,3,5,7]
    dates=[pd.to_datetime(table[0][i],format='%m/%d/%y').strftime('%Y-%m-%d') for i in columns]
    if len(set(dates))!=4 or dates[0]<dates[1]:raise ValueError('Invalid weekly level dates')
    if pd.Timestamp(dates[0])>=pd.Timestamp(report['report_release_at']):raise ValueError('Observation not before release')
    rows=[]
    labels=['Crude Oil Inputs','Gross Inputs','Operable Capacity','Percent Utilization']
    for label,m in zip(labels,['crude_inputs','gross_inputs','operable_capacity','utilization']):
        starts=[i for i,r in enumerate(table) if len(r)>1 and r[1].strip()==label]
        if len(starts)!=1:raise ValueError('Missing/duplicate weekly measurement block')
        start=starts[0]
        for j,(gid,name,_) in enumerate(REGIONS):
            r=table[start+j]
            if j and f'(PADD {j})' not in r[1]:raise ValueError('Weekly PADD layout mismatch')
            for col,period in zip(columns,dates):
                rows.append(base_row(report,e,gid,name,m,period,r[col],'percent' if m=='utilization' else 'thousand barrels/day','current' if col==2 else 'comparative'))
    return pd.DataFrame(rows)

def parse_monthly(b,report,e,page_text,title):
    table=list(csv.reader(io.StringIO(b.decode('cp1252'))))
    text=' '.join(' '.join(r) for r in table[:8])
    plain=BeautifulSoup(page_text,'html.parser').get_text(' ',strip=True)
    match=re.search(r'With Data for\s+('+'|'.join(MONTHS)+r')\s+(\d{4})',plain)
    if not match:
        match=re.search(r'(?<![-\w])('+'|'.join(MONTHS)+r')\s+(\d{4})',text)
    if not match:raise ValueError('No explicit monthly observation period')
    period=pd.Timestamp(f'{match.group(1)} 1 {match.group(2)}').strftime('%Y-%m')
    if pd.Timestamp(period)+pd.offsets.MonthEnd(0)>=pd.Timestamp(report['report_release_at']):raise ValueError('Monthly period not before release')
    # Layout is accepted only with all six district-total columns in order.
    hdr_index=next((i for i,r in enumerate(table) if any(re.sub(r'\s+','',c)=='U.S.Total' for c in r)),None)
    if hdr_index is None:raise ValueError('Monthly district header unavailable')
    header=table[hdr_index];us=[i for i,c in enumerate(header) if re.sub(r'\s+','',c)=='U.S.Total']
    totals=[i for i,c in enumerate(header) if c.strip()=='Total']
    p4=[i for i,c in enumerate(header) if 'Rocky Mountain' in c or c.strip()=='Rocky Mt.'];p5=[i for i,c in enumerate(header) if 'West Coast' in c]
    if len(totals)!=3 or len(us)!=1 or len(p4)!=1 or len(p5)!=1:raise ValueError('Unsupported monthly PADD header')
    cols=[us[0],*totals,p4[0],p5[0]]
    if cols[1:]!=sorted(cols[1:]) or us[0]<=p5[0]:raise ValueError('Monthly geography order mismatch')
    population='crude_inputs_refiner_blender' if 'Blender' in title else 'crude_inputs'
    rows=[]
    patterns=[('Crude Oil',population),('Gross Input (daily average)','gross_inputs'),('Operable Capacity (daily average)','operable_capacity'),('Operable Utilization Rate (percent)','utilization')]
    for label,m in patterns:
        matches=[r for r in table[hdr_index+1:] if any(re.fullmatch(re.escape(label)+r'[a-z0-9]*',c.strip()) for c in r[:3])]
        # Capacity is repeated in the crude-quality section; take atmospheric block only.
        if m=='operable_capacity':matches=[r for r in matches if r[0].strip()=='Atmospheric Crude Oil Distillation' or not r[0].strip() or (len(matches)==1)]
        if len(matches)!=1:raise ValueError(f'Monthly {m} block missing/ambiguous')
        r=matches[0]
        units='percent' if m=='utilization' else ('thousand barrels/month' if 'crude_inputs' in m else 'thousand barrels/day')
        for (gid,name,_),col in zip(REGIONS,cols):rows.append(base_row(report,e,gid,name,m,period,r[col],units,'current'))
    return pd.DataFrame(rows)

def candidates(store,source,start,end):
    kind='weekly' if source=='WPSR' else 'monthly'
    url=f'https://www.eia.gov/petroleum/supply/{kind}/archive/'
    b,e=store.get(url);soup=BeautifulSoup(b,'html.parser')
    prefix='wpsr_' if source=='WPSR' else 'psm_'
    urls=sorted(set(urljoin(url,a['href']) for a in soup.select('a[href]') if prefix in a['href']))
    selected=[]
    for u in urls:
        m=re.search(prefix+r'(\d{4})_(\d{2})(?:_(\d{2}))?',u)
        if not m:continue
        marker=f'{m[1]}-{m[2]}-{m[3] or "01"}'
        if start<=marker<=end:selected.append(u)
    if not selected:raise ValueError('Archive index empty/error or no matching reports')
    return selected

def collect_one(url,source,refresh=False):
    store=Store(refresh,namespace='eia_wpsr' if source=='WPSR' else 'eia_psm',timeout=(8,20),attempts=2)
    b,page=store.get(url);text=b.decode('cp1252')
    if 'Unexpected Error' in text:
        store.refresh=True;b,page=store.get(url);text=b.decode('cp1252');store.refresh=refresh
    if 'Unexpected Error' in text:raise ValueError('Official archive returned HTTP-200 error page')
    release,evidence=page_release(text)
    report=dict(report_type=source,report_id=f'EIA:{source}:{release}',report_release_at=release,release_timestamp_precision='date',release_time='',release_timezone='',release_date_evidence=evidence,release_evidence_raw_file=page['raw_file'],release_evidence_sha256=page['sha256'],report_url=url,retrieved_at=page['retrieved_at'])
    soup=BeautifulSoup(text,'html.parser')
    if source=='WPSR':
        links=[urljoin(url,a['href']) for a in soup.select('a[href]') if a['href'].endswith('/table2.csv')]
        if len(links)!=1:raise ValueError('No unique WPSR Table 2 CSV')
        title='Refiner Inputs and Utilization';table_url=links[0]
    else:
        matches=[]
        for tr in soup.select('tr'):
            title=tr.get_text(' ',strip=True)
            if 'Input' not in title or 'Refinery' not in title or 'PAD' not in title:continue
            for a in tr.select('a[href]'):
                if a['href'].endswith('.csv'):matches.append((title,urljoin(url,a['href'])))
        # Prefer refiner-only table; early combined population stays explicitly distinct.
        preferred=[x for x in matches if 'Blender' not in x[0]] or matches
        if len(preferred)!=1:raise ValueError('No unique machine-readable PSM refinery input table')
        title,table_url=preferred[0]
    b,e=store.get(table_url)
    report.update(report_vintage_id=report['report_id']+':'+e['sha256'][:16],table_url=table_url,table_title=title,table_raw_file=e['raw_file'],table_sha256=e['sha256'],table_retrieved_at=e['retrieved_at'])
    if source=='PSM':
        header_text=b.decode('cp1252')[:2000]
        explicit=r'('+'|'.join(MONTHS)+r')\s+\d{4}'
        if not re.search(r'With Data for\s+'+explicit,BeautifulSoup(text,'html.parser').get_text(' ',strip=True)) and not re.search(explicit,header_text):
            from pypdf import PdfReader
            pdf_url=table_url.replace('/csv/','/pdf/').replace('/txt/','/pdf/').replace('.csv','.pdf')
            pb,pe=store.get(pdf_url)
            pdf_text=re.sub(r'\s+',' ',' '.join(p.extract_text() or '' for p in PdfReader(io.BytesIO(pb)).pages))
            match=re.search(r'Refinery (?:and Blender )?Net Input[^,]{0,220},\s*('+explicit+r')',pdf_text)
            if not match:raise ValueError('No explicit observation month in archived table PDF')
            report.update(period_evidence=match.group(0),period_evidence_raw_file=pe['raw_file'],period_evidence_sha256=pe['sha256'])
            text+=' With Data for '+match.group(1)
    df=parse_weekly(b,report,e) if source=='WPSR' else parse_monthly(b,report,e,text,title)
    report.update(current_observation_period=df[df.period_role=='current'].observation_period.max(),observations=len(df))
    # Some delayed releases have two separately archived reporting periods.
    report['report_id']+= ':'+report['current_observation_period']
    report['report_vintage_id']=report['report_id']+':'+e['sha256'][:16]
    df['report_id']=report['report_id'];df['report_vintage_id']=report['report_vintage_id']
    marker=re.search(r'(?:wpsr|psm)_(\d{4})_(\d{2})(?:_(\d{2}))?',url)
    report['release_url_conflict']=bool(source=='WPSR' and marker and marker[3] and f'{marker[1]}-{marker[2]}-{marker[3]}'!=release and '_data.' not in url)
    # This is a review flag, never replacement evidence for a release date.
    if report['release_url_conflict']:raise ValueError('Explicit release conflicts with archive URL marker; corroboration required')
    return report,df

def checked_raw(e):
    b=(ROOT/e['raw_file']).read_bytes()
    if digest(b)!=e['sha256']:raise ValueError('Archive raw checksum mismatch')
    return b

def rebuild():
    reports=json.loads((OUT/'report_index.json').read_text());frames=[]
    for r in reports:
        b=checked_raw(dict(raw_file=r['table_raw_file'],sha256=r['table_sha256']))
        page=checked_raw(dict(raw_file=r['release_evidence_raw_file'],sha256=r['release_evidence_sha256']))
        text=page.decode('cp1252');release,evidence=page_release(text)
        if release!=r['report_release_at'] or evidence!=r['release_date_evidence']:raise ValueError('Release evidence changed')
        e=dict(raw_file=r['table_raw_file'],sha256=r['table_sha256'],retrieved_at=r['table_retrieved_at'],url=r['table_url'])
        if r.get('period_evidence'):
            checked_raw(dict(raw_file=r['period_evidence_raw_file'],sha256=r['period_evidence_sha256']))
            match=re.search(r'('+'|'.join(MONTHS)+r')\s+\d{4}',r['period_evidence'])
            text+=' With Data for '+match.group(0)
        frames.append(parse_weekly(b,r,e) if r['report_type']=='WPSR' else parse_monthly(b,r,e,text,r['table_title']))
    return write_outputs(reports,frames)

def validate(df,reports):
    df=df.copy()
    df['standardized_value']=pd.to_numeric(df.standardized_value.replace('',None),errors='raise')
    errors=[]
    key=['report_vintage_id','measurement_id','geographic_id','observation_period']
    if df.duplicated(key).any():errors.append('duplicate vintage records')
    for c in ['raw_file','raw_sha256','report_release_at','source_url','release_date_evidence','retrieved_at']:
        if df[c].isna().any() or df[c].astype(str).eq('').any():errors.append('missing '+c)
    if not df.geographic_id.isin([r[0] for r in REGIONS]).all():errors.append('geography')
    if not df.period_role.isin(['current','comparative']).all():errors.append('period role')
    if not df.release_timestamp_precision.eq('date').all():errors.append('release precision')
    for r in reports:
        page=checked_raw(dict(raw_file=r['release_evidence_raw_file'],sha256=r['release_evidence_sha256']))
        if page_release(page.decode('cp1252'))[0]!=r['report_release_at']:errors.append('report release evidence')
    for row in df.to_dict('records'):
        original=archive_numeric(row['original_value']);value=numeric(row['standardized_value'])
        if original is None:continue
        factor=1 if row['measurement_id']=='utilization' else .001
        if row['original_units']=='thousand barrels/month':factor/=pd.Timestamp(row['observation_date']).days_in_month
        if value is None or abs(original*factor-value)>1e-9:errors.append('conversion');break
        if row['measurement_id']=='utilization' and row['standardized_units']!='percent':errors.append('utilization units');break
        if row['measurement_id']=='operable_capacity' and row['capacity_basis']!='calendar_day':errors.append('capacity basis');break
        if row['frequency']=='weekly' and pd.Timestamp(row['observation_date']).dayofweek!=4:errors.append('weekly convention');break
        if row['observation_date']>=row['report_release_at']:errors.append('observation/release order');break
    v=pd.to_numeric(df.standardized_value,errors='coerce')
    if not v.isna().equals(df.missingness_flag.astype(bool)):errors.append('missingness')
    for path,sha in df[['raw_file','raw_sha256']].drop_duplicates().itertuples(index=False,name=None):
        checked_raw(dict(raw_file=path,sha256=sha))
    flows=df[df.measurement_id!='utilization'].pivot(index=['report_vintage_id','measurement_id','observation_period'],columns='geographic_id',values='standardized_value')
    recon=(flows[['PADD'+str(i) for i in range(1,6)]].sum(axis=1,min_count=5)-flows.US).dropna()
    p=df.pivot(index=['report_vintage_id','geographic_id','observation_period'],columns='measurement_id',values='standardized_value')
    residuals=(p.gross_inputs/p.operable_capacity*100-p.utilization).dropna()
    return dict(reports=len(reports),observations=len(df),errors=errors,missing_values=int(v.isna().sum()),regional_comparisons=len(recon),regional_flags=int(recon.abs().gt(.006).sum()),utilization_comparisons=len(residuals),utilization_flags_above_025pp=int(residuals.abs().gt(.25).sum()))

def write_outputs(reports,frames):
    OUT.mkdir(parents=True,exist_ok=True)
    df=pd.concat(frames,ignore_index=True).sort_values(['report_vintage_id','measurement_id','geographic_id','observation_period'])
    summary=validate(df,reports)
    if summary['errors']:raise ValueError('Archive validation failed: '+str(summary['errors']))
    df.to_csv(OUT/'refinery_observations.csv',index=False)
    keys=['report_vintage_id','geographic_id','observation_period']
    p=df.pivot(index=keys,columns='measurement_id',values='standardized_value')[['gross_inputs','operable_capacity','utilization']].dropna()
    tokens=df[df.measurement_id=='utilization'].set_index(keys).original_value.astype(str).reindex(p.index)
    decimals=tokens.map(lambda t:len(t.split('.')[1]) if '.' in t else 0)
    low=(p.gross_inputs-.0005)/(p.operable_capacity+.0005)*100;high=(p.gross_inputs+.0005)/(p.operable_capacity-.0005)*100;half=.5*10.**(-decimals)
    ratios=pd.DataFrame({'residual_percentage_points':p.gross_inputs/p.operable_capacity*100-p.utilization,'utilization_display_decimal_places':decimals,'nearest_rounding_compatible':(low<=p.utilization+half)&(high>=p.utilization-half)})
    ratios.reset_index().to_csv(OUT/'utilization_consistency.csv',index=False)
    pd.DataFrame(reports).sort_values(['report_type','report_release_at']).to_csv(OUT/'releases.csv',index=False)
    df.groupby(['source','frequency','measurement_id','geographic_id']).agg(start=('observation_period','min'),end=('observation_period','max'),observations=('observation_period','size'),vintages=('report_vintage_id','nunique'),numeric_observations=('standardized_value','count')).reset_index().to_csv(OUT/'coverage.csv',index=False)
    (ROOT/'notes/vintage_validation_summary.json').write_text(json.dumps(summary,indent=2))
    return summary

def collect(source,start,end,refresh=False,workers=4):
    OUT.mkdir(parents=True,exist_ok=True)
    urls=candidates(Store(refresh,namespace='eia_archives'),source,start,end)
    existing=json.loads((OUT/'report_index.json').read_text()) if (OUT/'report_index.json').exists() else []
    reports={r['report_vintage_id']:r for r in existing};failures=[];success=0
    def worker(url):
        try:return url,collect_one(url,source,refresh),None
        except (ValueError,RuntimeError,IndexError,KeyError) as err:return url,None,str(err)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for url,result,error in pool.map(worker,urls):
            if error:failures.append(dict(report_type=source,url=url,reason=error))
            else:
                r,df=result;reports[r['report_vintage_id']]=r;success+=1
            if (success+len(failures))%50==0:print('Archive progress:',success,'parsed;',len(failures),'unrecovered',flush=True)
    (OUT/'report_index.json').write_text(json.dumps(sorted(reports.values(),key=lambda r:r['report_vintage_id']),indent=2))
    failure_path=OUT/'recovery_gaps.csv'
    old=pd.read_csv(failure_path).to_dict('records') if failure_path.exists() and failure_path.stat().st_size>2 else []
    # Preserve other sources/ranges; clear recovered URLs only.
    old=[r for r in old if r['url'] not in urls]
    pd.DataFrame(old+failures,columns=['report_type','url','reason']).to_csv(failure_path,index=False)
    summary=rebuild() if reports else dict(reports=0,observations=0)
    print(json.dumps(dict(summary,attempted=len(urls),successful_this_run=success,unrecovered_this_run=len(failures)),indent=2))

def available_reports(df,prediction_date):
    """Date-only releases: strictly earlier civil date, Eastern release calendar.

    A timezone-aware cutoff is first converted to America/New_York. This avoids
    giving data released that day to an intraday prediction with unknown time.
    """
    cutoff=pd.Timestamp(prediction_date)
    if cutoff.tzinfo:cutoff=cutoff.tz_convert('America/New_York')
    date=cutoff.strftime('%Y-%m-%d')
    return df[df.release_timestamp_precision.eq('date') & df.report_release_at.notna() & df.report_release_at.lt(date)].copy()

def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['collect','rebuild','validate','availability-demo']);p.add_argument('--source',choices=['WPSR','PSM'],default='WPSR');p.add_argument('--start',default='2000-01-01');p.add_argument('--end',default='2026-10-10');p.add_argument('--refresh',action='store_true');p.add_argument('--workers',type=int,choices=range(1,5),default=4);p.add_argument('--prediction-date',default='2025-02-01')
    a=p.parse_args()
    if a.command=='collect':collect(a.source,a.start,a.end,a.refresh,a.workers)
    elif a.command=='rebuild':print(json.dumps(rebuild(),indent=2))
    else:
        df=pd.read_csv(OUT/'refinery_observations.csv',keep_default_na=False,low_memory=False);reports=json.loads((OUT/'report_index.json').read_text())
        if a.command=='validate':
            s=validate(df,reports);print(json.dumps(s,indent=2))
            if s['errors']:raise SystemExit(1)
        else:
            selected=available_reports(df,a.prediction_date)
            print(json.dumps(dict(prediction_date=a.prediction_date,reports=selected.report_vintage_id.nunique(),observations=len(selected),latest_release=selected.report_release_at.max() if len(selected) else None,rule='release civil date strictly before prediction civil date in America/New_York'),indent=2))
if __name__=='__main__':main()
