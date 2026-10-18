"""Official EIA spot series; retain negative values and incomplete-month diagnostics."""
import json
import time
import urllib.request
import re
from html.parser import HTMLParser
import pandas as pd
import numpy as np
from src.common import ROOT, config, sha, timestamp, write_json

def download(offline=False):
    manifest = ROOT / 'data/raw/price_manifest.json'
    if manifest.exists():
        m = json.loads(manifest.read_text(encoding='utf-8'))
        for r in m['files']:
            if sha(ROOT/r['file']) != r['sha256']:
                raise ValueError('Price raw checksum mismatch')
        if any(r.get('frequency') == 'html' for r in m['files']):
            return m
        if offline:
            raise FileNotFoundError('Official daily HTML comparison missing')
    else:
        m = None
    if offline:
        raise FileNotFoundError('Saved official prices missing')
    records = m['files'] if m else []
    for frequency in (['html'] if m else ['daily','monthly','html']):
        url = config('sources')['target']['definition_url'] if frequency == 'html' else config('sources')['target'][frequency+'_url']
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={'User-Agent':'WTIModelResearch/1.0'})
                with urllib.request.urlopen(req, timeout=60) as response:
                    b = response.read(); headers = dict(response.headers)
                break
            except Exception:
                if attempt == 2: raise
                time.sleep(2*(attempt+1))
        path = 'data/raw/WTI_spot_daily.html' if frequency == 'html' else f'data/raw/WTI_spot_{frequency}.xls'
        (ROOT/path).write_bytes(b)
        records.append(dict(frequency=frequency,file=path, url=url, sha256=sha(ROOT/path), bytes=len(b), retrieved_at=timestamp(), http_headers=headers))
    m = dict(series='RWTC', definition=config('sources')['target']['definition'], files=records,
             source='Official EIA credential-free downloads; spot FOB, not futures', availability='Latest revised histories; original first-release dates unknown')
    write_json('data/raw/price_manifest.json',m)
    return m

def parse_xls(path):
    a = pd.read_excel(path, sheet_name='Data 1', header=None)
    if 'RWTC' not in str(a.iloc[1,1]) or config('sources')['target']['definition'] not in str(a.iloc[2,1]):
        raise ValueError('Expected Cushing WTI spot series, dollars/barrel')
    d = a.iloc[3:,:2].copy(); d.columns=['date','price']
    d = d[d.date.notna()]; d['date']=pd.to_datetime(d.date)
    tokens = d.price.astype(str).str.strip()
    missing = tokens.isin(['nan','-','--','NA','N/A','','W']) | d.price.isna()
    d['price'] = pd.to_numeric(d.price.where(~missing), errors='raise')
    if d.date.duplicated().any(): raise ValueError('Duplicate daily dates')
    return d.sort_values('date').reset_index(drop=True)

class TableRows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows=[]; self.row=[]; self.cell=None
    def handle_starttag(self, tag, attrs):
        if tag == 'tr': self.row=[]
        if tag == 'td': self.cell=''
    def handle_data(self, data):
        if self.cell is not None: self.cell+=data
    def handle_endtag(self,tag):
        if tag == 'td' and self.cell is not None:
            self.row.append(self.cell.strip()); self.cell=None
        if tag == 'tr': self.rows.append(self.row)

def parse_daily_html(path):
    p = TableRows(); text=path.read_text(encoding='utf-8',errors='replace'); p.feed(text)
    if 'Cushing, OK WTI Spot Price FOB' not in text: raise ValueError('HTML target mismatch')
    records=[]
    for r in p.rows:
        if len(r) != 6: continue
        match=re.fullmatch(r'\s*(\d{4})\s+([A-Za-z]{3})-\s*(\d{1,2})\s+to\s+[A-Za-z]{3}-\s*\d{1,2}',r[0])
        if not match: continue
        year, mon, day=match.groups()
        start=pd.Timestamp(__import__('datetime').datetime.strptime(f'{year} {mon} {day}','%Y %b %d'))
        if start.weekday()!=0: raise ValueError('Unexpected weekly HTML date convention')
        for i, token in enumerate(r[1:]):
            if token.strip() in ['', '-', '--', 'NA']: continue
            records.append(dict(date=start+pd.Timedelta(days=i), price=float(token.replace(',',''))))
    d=pd.DataFrame(records).sort_values('date').reset_index(drop=True)
    if d.empty or d.date.duplicated().any(): raise ValueError('Invalid HTML history')
    return d

def monthly_target(daily, as_of, weekday_fraction=0.70, end_tolerance=7):
    d = daily.copy(); d['month']=d.date.dt.to_period('M')
    if d.date.duplicated().any(): raise ValueError('Duplicate dates')
    g = d.groupby('month')
    t = g.price.agg(wti_price='mean',daily_count='count',source_rows='size',minimum_daily_price='min',maximum_daily_price='max')
    t['first_observation']=g.apply(lambda x: x.loc[x.price.notna(),'date'].min())
    t['last_observation']=g.apply(lambda x: x.loc[x.price.notna(),'date'].max())
    t['weekdays']= [len(pd.bdate_range(m.start_time,m.end_time)) for m in t.index]
    t['missing_weekdays']=t.weekdays-t.daily_count
    t['weekday_fraction']=t.daily_count/t.weekdays
    t['days_to_month_end']=[(m.end_time.normalize()-v).days if pd.notna(v) else np.nan for m,v in zip(t.index,t.last_observation)]
    t['unfinished_month'] = t.index >= pd.Timestamp(as_of).to_period('M')
    t['materially_incomplete']=(t.weekday_fraction<weekday_fraction)|(t.days_to_month_end>end_tolerance)|t.wti_price.isna()
    t['reported_nonpositive_count']=g.price.apply(lambda x:int((x.dropna()<=0).sum()))
    t['eligible_target']=~t.unfinished_month & ~t.materially_incomplete
    t.index.name='month'
    return t

def build(offline=False):
    download(offline)
    xls = parse_xls(ROOT/'data/raw/WTI_spot_daily.xls')
    html = parse_daily_html(ROOT/'data/raw/WTI_spot_daily.html')
    comparison=xls.set_index('date').rename(columns={'price':'xls_price'}).join(html.set_index('date').rename(columns={'price':'html_price'}),how='outer')
    comparison['difference']=comparison.xls_price-comparison.html_price
    discrepancies=comparison[comparison.xls_price.isna()|comparison.html_price.isna()|comparison.difference.abs().gt(0.000001)]
    discrepancies.to_csv(ROOT/'results/tables/daily_xls_html_discrepancies.csv')
    # HTML only supplements dates absent in XLS; conflicts require investigation.
    if comparison.difference.abs().gt(0.000001).any(): raise ValueError('Conflicting official daily observations')
    daily=comparison.html_price.combine_first(comparison.xls_price).rename('price').reset_index()
    daily.to_csv(ROOT/'data/processed/wti_daily.csv',index=False)
    e = config('experiment')
    t = monthly_target(daily,e['as_of_date'],e['target_min_weekday_fraction'],e['target_end_tolerance_days'])
    monthly = parse_xls(ROOT/'data/raw/WTI_spot_monthly.xls')
    reference = monthly.assign(month=monthly.date.dt.to_period('M')).set_index('month').price
    t['eia_published_monthly']=reference.reindex(t.index)
    t['difference_from_eia_monthly']=t.wti_price-t.eia_published_monthly
    t['published_monthly_disagreement']=t.difference_from_eia_monthly.abs().gt(0.011)
    checks=t.loc[(t.index>=pd.Period(e['start'])) & ~t.unfinished_month]
    # Both official daily representations have identical holes. The experiment estimates
    # means of available reported daily values; do not synthesize prices from monthly totals.
    write_json('results/tables/target_quality_summary.json',dict(
        daily_xls_rows=len(xls),daily_html_rows=len(html),daily_representation_discrepancies=len(discrepancies),
        disagreement_months_since_start=int(checks.published_monthly_disagreement.sum()),
        materially_incomplete_months_since_start=int(checks.materially_incomplete.sum()),
        max_absolute_mean_disagreement=float(checks.difference_from_eia_monthly.abs().max()),
        investigation='Official XLS and HTML daily observations agree exactly, including historical holes; monthly EIA means differ in 89 months in retrieved window. Root cause of missing daily reports is unresolved. Keep available reported daily mean; no reverse engineering or monthly substitution.',
        negative_observations=daily.loc[daily.price.le(0)].to_dict('records')))
    t.to_csv(ROOT/'data/processed/target_monthly_audit.csv')
    return t
