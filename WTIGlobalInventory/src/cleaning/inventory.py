import csv
import io
import re
import html
from datetime import datetime
import pandas as pd
from src.collectors.eia import ROOT, verify

def record(spec, date, original, units, m, vintage, release=''):
    missing = str(original).strip() in {'nan', '-', '--', 'NA', 'W', ''}
    value = None if missing else float(str(original).replace(',', ''))
    return dict(source='EIA', series_id=spec['series_id'], geography_id=spec['geography_id'],
                geography_name=spec['geography_name'], product_definition=spec['definition'],
                inventory_category=spec['category'], parent_series_id=spec.get('parent_series_id', ''),
                observation_period=date, frequency='weekly', original_value=str(original),
                original_units=units, inventory_million_barrels=value / 1000 if units == 'thousand barrels' and value is not None else value,
                retrieved_at=m['retrieved_at'], release_date=release, release_datetime='',
                release_timezone='', release_precision='date' if release else 'unknown',
                vintage_id=vintage, raw_file=m['raw_file'], raw_sha256=m['sha256'],
                missingness_flag='source_missing' if missing else '',
                methodology_change_flag='lease_stocks_excluded_2005' if spec['series_id']=='WCESTUS1' and '2005-01-01' <= date <= '2005-01-07' else '')

def parse_history(spec, m):
    verify(m)
    x = pd.read_excel(ROOT / m['raw_file'], sheet_name='Data 1', header=None)
    if str(x.iloc[1, 1]).strip() != spec['series_id']:
        raise ValueError('Unexpected source key')
    if 'Thousand Barrels' not in str(x.iloc[2, 1]) or spec['title_fragment'] not in str(x.iloc[2, 1]):
        raise ValueError('Unexpected definition or units')
    rows=[]
    for date, value in x.iloc[3:, :2].itertuples(index=False, name=None):
        if pd.isna(date):
            continue
        rows.append(record(spec, pd.Timestamp(date).strftime('%Y-%m-%d'), value,
                           'thousand barrels', m, 'snapshot:' + m['retrieved_at']))
    return rows

def archive_metadata(m):
    verify(m)
    text = html.unescape(re.sub('<[^>]+>', ' ', (ROOT / m['raw_file']).read_text(errors='replace')))
    def get(pattern):
        match = re.search(pattern, text, re.I)
        if not match:
            raise ValueError('Archive date not explicitly present in page')
        return datetime.strptime(match.group(1), '%B %d, %Y').strftime('%Y-%m-%d')
    return get(r'Release Date:\s*([A-Za-z]+\s+\d{1,2},\s+\d{4})'), get(r'Data for week ending\s*([A-Za-z]+\s+\d{1,2},\s+\d{4})')

def parse_archive(specs, m, page):
    verify(m)
    release, observation = archive_metadata(page)
    rows=list(csv.reader(io.StringIO((ROOT/m['raw_file']).read_text(errors='replace'))))
    rows=[r for r in rows if r]
    if pd.to_datetime(rows[0][1]).strftime('%Y-%m-%d') != observation:
        raise ValueError('Archive observation date mismatch')
    output=[]
    for spec in specs:
        matches=[r for r in rows if r[0].strip()==spec['archive_label']]
        if len(matches)!=1:
            raise ValueError('Archive stock label is ambiguous or missing')
        r=record(spec, observation, matches[0][1], 'million barrels', m, 'WPSR:'+release, release)
        r['release_evidence_file']=page['raw_file']
        r['release_evidence_sha256']=page['sha256']
        output.append(r)
    return output
