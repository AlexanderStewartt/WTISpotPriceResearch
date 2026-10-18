"""Official, date-indexed STEO artifacts; no current API masquerading as vintages."""
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from urllib.parse import urljoin,urlparse
from bs4 import BeautifulSoup
import pandas as pd
from src.collectors.common import Client,ROOT,utc

ARCHIVE='https://www.eia.gov/outlooks/steo/outlook.php'
OUT=ROOT/'data/processed/supply_expectations'
MONTHS='January February March April May June July August September October November December'.split()

def discover(body,meta,start='2000-01',end=None):
    end=end or date.today().strftime('%Y-%m')
    releases=[]
    for row in BeautifulSoup(body,'html.parser').find_all('tr'):
        cells=row.find_all('td')
        if len(cells)<3:continue
        issue=cells[0].get_text(' ',strip=True)
        match=re.fullmatch(r'('+ '|'.join(MONTHS)+r') (\d{4})',issue)
        if not match:continue
        period=f'{match[2]}-{MONTHS.index(match[1])+1:02d}'
        if not start<=period<=end:continue
        # An explicit source table date is mandatory; issue filenames are never used.
        timing=cells[1].get_text(' ',strip=True)
        if not re.fullmatch(r'\d{1,2}/\d{1,2}/\d{4}',timing):
            raise ValueError('Archive issue has unsupported explicit release date precision')
        released=pd.to_datetime(timing,format='%m/%d/%Y').date().isoformat()
        urls={'pdf_url':'','workbook_url':'','notice_url':''}
        for a in row.find_all('a',href=True):
            label=a.get_text(' ',strip=True);url=urljoin(ARCHIVE,a['href'])
            if urlparse(url).hostname!='www.eia.gov':raise ValueError('Nonofficial archive artifact')
            if re.search(r'/(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\d\d\.pdf$',url,re.I):urls['pdf_url']=url
            elif re.search(r'\.xlsx?$',url,re.I):urls['workbook_url']=url
            elif 'notice' in label.lower():urls['notice_url']=url
        if not urls['pdf_url']:raise ValueError('Issue has no identified full report PDF')
        if released>date.today().isoformat():continue
        releases.append({'release_id':'EIA_STEO_'+period,'issue_period':period,'issue_label':issue,
            'source':'EIA Short-Term Energy Outlook','release_date':released,'release_time':'','release_timezone':'',
            'timing_precision':'date','timing_evidence':'official_archive_issue_table',
            'timing_evidence_url':ARCHIVE,'timing_raw_path':meta['raw_path'],'timing_raw_sha256':meta['sha256'],
            'timing_retrieved_at':meta['retrieved_at'],
            'release_date_review_flag':'weekend_archive_date_requires_review' if pd.Timestamp(released).weekday()>=5 else '',
            **urls})
    releases=sorted(releases,key=lambda x:x['issue_period'])
    if len({x['release_id'] for x in releases})!=len(releases):raise ValueError('Duplicate archive issues')
    if not releases:raise ValueError('No archived releases in selected interval')
    return releases

def artifact(release,kind,url,refresh):
    suffix='.'+url.rsplit('.',1)[1] if kind in ['pdf','workbook'] else '.html'
    body,meta=Client('steo',refresh).get(url,suffix=suffix)
    if kind=='pdf' and not body.startswith(b'%PDF'):raise ValueError('Archived report is not PDF')
    if kind=='workbook' and not (body.startswith(b'PK') or body.startswith(bytes.fromhex('D0CF11E0'))):raise ValueError('Archived workbook is not XLS/XLSX')
    return dict(meta,release_id=release['release_id'],artifact_kind=kind,download_url=url,
                artifact_id=release['release_id']+':'+kind,byte_count=len(body))

def collect(start='2000-01',end=None,pilot=False,refresh=False):
    OUT.mkdir(parents=True,exist_ok=True)
    body,meta=Client('steo',refresh).get(ARCHIVE,suffix='.html')
    releases=discover(body,meta,start,end)
    if pilot:releases=[r for r in releases if r['issue_period'] in ['2024-01','2024-02','2024-03']]
    if not releases:raise ValueError('Pilot selection is empty')
    # Persist exact URLs, dates and missing machine-file coverage BEFORE bulk artifacts.
    pd.DataFrame(releases).to_csv(OUT/'collection_plan.csv',index=False)
    print(f'STEO plan: {len(releases)} dated releases, {sum(bool(r["workbook_url"]) for r in releases)} machine files.',flush=True)
    jobs=[(r,k,r[url]) for r in releases for k,url in [('pdf','pdf_url'),('workbook','workbook_url'),('notice','notice_url')] if r[url]]
    artifacts=[];failures=[]
    # Small, bounded concurrent HTTP requests; each worker has its own Session.
    with ThreadPoolExecutor(max_workers=4) as pool:
        pending={pool.submit(artifact,r,k,u,refresh):(r,k,u) for r,k,u in jobs}
        for n,future in enumerate(as_completed(pending),1):
            r,k,u=pending[future]
            try:artifacts.append(future.result())
            except (RuntimeError,ValueError,OSError):
                failures.append({'release_id':r['release_id'],'artifact_kind':k,'download_url':u,'status':'download_failed_details_suppressed'})
            if n%20==0 or n==len(jobs):print(f'STEO artifacts: {n}/{len(jobs)}; failures {len(failures)}.',flush=True)
    run={'completed_at':utc(),'archive_reference':meta,'selection':{'start':start,'end':end,'pilot':pilot},
         'releases':releases,'artifacts':sorted(artifacts,key=lambda a:(a['release_id'],a['artifact_kind'])),'failures':failures,
         'original_first_posting_guaranteed':False}
    folder=ROOT/'data/raw/steo';path=folder/('run_'+pd.Timestamp(run['completed_at']).strftime('%Y%m%dT%H%M%S%f')+'.json')
    path.write_text(json.dumps(run,indent=2),encoding='utf-8');run['run_manifest']=path.relative_to(ROOT).as_posix()
    pointer=OUT/('pilot_run.json' if pilot else 'run.json');pointer.write_text(json.dumps(run,indent=2),encoding='utf-8')
    return run

def replay(pilot=False):
    run=json.loads((OUT/('pilot_run.json' if pilot else 'run.json')).read_text(encoding='utf-8'))
    for a in [run['archive_reference']]+run['artifacts']:
        if hashlib.sha256((ROOT/a['raw_path']).read_bytes()).hexdigest()!=a['sha256']:raise ValueError('STEO raw checksum mismatch')
    # Reconstruct publication evidence from hashed HTML, rather than trusting an
    # editable processed pointer to assign dates to otherwise valid source bytes.
    expected=discover((ROOT/run['archive_reference']['raw_path']).read_bytes(),run['archive_reference'],run['selection']['start'],run['selection']['end'])
    if pilot:expected=[r for r in expected if r['issue_period'] in ['2024-01','2024-02','2024-03']]
    if expected!=run['releases']:raise ValueError('STEO release metadata differs from saved official archive')
    index={r['release_id']:r for r in expected}
    for a in run['artifacts']:
        if a['download_url']!=index[a['release_id']][a['artifact_kind']+'_url']:raise ValueError('STEO artifact URL provenance mismatch')
    return run

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--pilot',action='store_true');p.add_argument('--refresh',action='store_true');p.add_argument('--start',default='2000-01');p.add_argument('--end');a=p.parse_args()
    collect(a.start,a.end,a.pilot,a.refresh)
