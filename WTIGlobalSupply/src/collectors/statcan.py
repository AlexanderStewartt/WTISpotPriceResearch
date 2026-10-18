import argparse
import io
import json
import zipfile
import re
from bs4 import BeautifulSoup
import pandas as pd
from src.collectors.common import Client, ROOT
from src.cleaning.schema import record, save

BASE = 'https://www150.statcan.gc.ca/t1/wds/rest/'

def download(client, pid):
    body, _ = client.get(BASE+'getFullTableDownloadCSV/'+pid+'/en')
    payload = json.loads(body)
    if payload['status'] != 'SUCCESS': raise ValueError('StatCan WDS download lookup failed')
    url = payload['object']
    if not url.startswith('https://www150.statcan.gc.ca/'):
        raise ValueError('Unexpected download host')
    body, meta = client.get(url,suffix='.zip')
    archive = zipfile.ZipFile(io.BytesIO(body))
    filename = pid+'.csv'
    df = pd.read_csv(archive.open(filename),encoding='utf-8-sig',low_memory=False)
    # Read ZIP in memory only: untouched archive is the provenance artifact.
    metadata_name = next(n for n in archive.namelist() if 'MetaData' in n)
    metadata_text = archive.read(metadata_name).decode('utf-8-sig')
    return df,meta,metadata_text

def collect(client,pid,inspect=False):
    df,meta,metadata_text = download(client,pid)
    canada = df[df.GEO.eq('Canada')]
    if inspect:
        print('Columns:',list(df.columns))
        for col in df.columns[3:]:
            if canada[col].nunique() < 80:
                print(col,canada[col].dropna().unique().tolist())
        print('Coverage:',df.REF_DATE.min(),df.REF_DATE.max())
        print(metadata_text[-18000:])
        return
    rows=[]
    page,_=client.get('https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid='+pid+'01',suffix='.html')
    text=BeautifulSoup(page,'html.parser').get_text(' ',strip=True)
    match=re.search(r'Release date:\s*(\d{4}-\d{2}-\d{2})',text)
    released=match.group(1) if match else ''
    current = pid == '25100063'
    dim = 'Supply and disposition'
    if current:
        selected = canada[canada[dim].isin(['Crude oil production','Equivalent products production']) & canada.UOM.eq('Barrels')]
    else:
        selected = canada[canada[dim].isin(['Total crude production','Heavy crude oil',
                     'Light and medium crude oil','Synthetic crude oil','Crude bitumen',
                     'Condensate','Pentanes plus']) & canada.UOM.eq('Cubic metres')]
    for _,d in selected.iterrows():
        label = d[dim]
        definition = ('crude_only' if label in ['Crude oil production','Total crude production'] else
                      'equivalent_products' if label == 'Equivalent products production' else
                      'crude_and_equivalent' if 'Total' in label else 'component:'+label)
        scalar = {'units':1,'thousands':1000,'millions':1000000}.get(d['SCALAR_FACTOR'])
        if scalar is None: raise ValueError('Unknown StatCan scalar')
        native = d['VALUE'] * scalar
        # Retain source native monthly volumes; do not blend unlike definitions.
        rows.append(record(meta,country_code='CAN',country='Canada',period=d.REF_DATE,
                           value=native,unit='barrels_per_month' if current else 'cubic_metres_per_month',
                           product_definition=definition,source='Statistics Canada',
                           source_release_date=released,
                           series_id=f"{pid}:{d['VECTOR']}",series_name=label,
                           source_unit=f"{d['SCALAR_FACTOR']} {d.UOM}",source_value=d.VALUE,
                           status=';'.join(str(d[c]) for c in ['STATUS','SYMBOL','TERMINATED'] if pd.notna(d[c])),
                           definition_break='25-10-0014 and 25-10-0063 not directly comparable',
                           transformation=f'multiply source scalar by {scalar}'))
    return save(rows,'statcan_'+pid)

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('pid',choices=['25100014','25100063'])
    parser.add_argument('--inspect',action='store_true')
    parser.add_argument('--refresh',action='store_true')
    args=parser.parse_args()
    collect(Client('statcan',args.refresh),args.pid,args.inspect)
