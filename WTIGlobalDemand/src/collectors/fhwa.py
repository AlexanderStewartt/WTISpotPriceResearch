from urllib.parse import urljoin
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
from .common import fetch
INDEX='https://www.fhwa.dot.gov/policyinformation/travel_monitoring/tvt.cfm'
def parse(p,m,url):
    d=pd.read_excel(p,sheet_name='SAVMT')
    d.columns=[str(c).upper() for c in d.columns]
    if list(d.columns)!=['OBS_DATE','VMT','VMT_D11']: raise ValueError('FHWA SAVMT schema changed')
    meta=pd.read_excel(p,sheet_name='Data',header=1).iloc[1]
    token=str(meta['PUBLISH_DATE']).replace(',',', ')
    release=datetime.strptime(' '.join(token.split()),'%B %d, %Y').strftime('%Y-%m-%d')
    rows=[]
    for r in d.itertuples(index=False):
        if pd.isna(r.OBS_DATE): continue
        for field,adjustment in [('VMT','not_seasonally_adjusted'),('VMT_D11','seasonally_adjusted')]:
            value=getattr(r,field)
            rows.append(dict(source='fhwa',series_id=field,geography_id='US',geography_name='United States',measurement='vehicle_miles_traveled',definition='All U.S. roads and streets; monthly traffic-count estimate benchmarked to HPMS',measurement_type='activity_indicator',period=pd.Timestamp(r.OBS_DATE).strftime('%Y-%m'),frequency='M',original_value=value,original_unit='million_vehicle_miles',standardized_value=value/1000 if pd.notna(value) else None,standardized_unit='billion_vehicle_miles',quality_code='',seasonal_adjustment=adjustment,release_date=release,release_precision='date',release_information_scope='report_vintage_not_first_observation_release',dataset_vintage_type='archived_report_history',vintage_id=url.split('/')[-1],**m))
    return pd.DataFrame(rows)
def collect(offline=False,refresh=False):
    p,m=fetch('fhwa',INDEX,offline,refresh)
    links=[urljoin(INDEX,a['href']) for a in BeautifulSoup(p.read_bytes(),'html.parser').find_all('a',href=True) if a['href'].endswith('.xlsx') and 'tvt/' in a['href']]
    if not links: raise ValueError('No current FHWA workbook found')
    p,m=fetch('fhwa',links[0],offline,refresh)
    return parse(p,m,links[0])
