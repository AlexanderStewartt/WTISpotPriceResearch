import pandas as pd
from bs4 import BeautifulSoup
import re,json
from .common import fetch
from .common import ROOT
from src.cleaning.units import numeric
SERIES = {'total_petroleum':('WRPUPUS2','MTTUPUS2'), 'finished_motor_gasoline':('WGFUPUS2','MGFUPUS2'), 'distillate_fuel_oil':('WDIUPUS2','MDIUPUS2'), 'kerosene_type_jet_fuel':('WKJUPUS2','MKJUPUS2')}
def verify_title(title,product,freq):
    expected={'total_petroleum':'Crude Oil and Petroleum Products' if freq=='M' else 'Petroleum Products','finished_motor_gasoline':'Finished Motor Gasoline','distillate_fuel_oil':'Distillate Fuel Oil','kerosene_type_jet_fuel':'Kerosene-Type Jet Fuel'}[product]
    if expected not in title or ('Finished Petroleum Products' in title and product=='total_petroleum'): raise ValueError('EIA definition mismatch: '+title)
def collect(offline=False, refresh=False):
    rows=[]
    for product, ids in SERIES.items():
        for freq, sid in zip(('W','M'),ids):
            url=f'https://www.eia.gov/dnav/pet/hist_xls/{sid}{freq.lower()}.xls'
            p,m=fetch('eia',url,offline,refresh)
            d=pd.read_excel(p,sheet_name='Data 1',header=2)
            if len(d.columns)!=2 or 'Product Supplied' not in str(d.columns[1]): raise ValueError(f'Unexpected EIA schema: {d.columns}')
            if 'Thousand Barrels per Day' not in str(d.columns[1]): raise ValueError('Unexpected EIA units')
            title=str(d.columns[1]); verify_title(title,product,freq)
            book=pd.read_excel(p,sheet_name=0,header=None)
            release=''
            for r in book.itertuples(index=False,name=None):
                if any(str(v).strip()=='Release Date:' for v in r):
                    i=next(i for i,v in enumerate(r) if str(v).strip()=='Release Date:')
                    release=pd.to_datetime(r[i+1]).strftime('%Y-%m-%d')
            observations=list(d.itertuples(index=False,name=None))
            if freq=='W':
                hp,hm=fetch('eia',f'https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s={sid}&f=W',offline,refresh)
                observations=[]
                for tr in BeautifulSoup(hp.read_bytes(),'html.parser').find_all('tr'):
                    cells=[c.get_text(' ',strip=True) for c in tr.find_all('td',recursive=False)]
                    if not cells or not re.fullmatch(r'\d{4}-[A-Za-z]{3}',cells[0]): continue
                    year=cells[0][:4]
                    for i in range(1,len(cells)-1,2):
                        if re.fullmatch(r'\d{2}/\d{2}',cells[i]):
                            numeric(cells[i+1]); observations.append((pd.Timestamp(year+'-'+cells[i].replace('/','-')),cells[i+1]))
                if not observations: raise ValueError('Empty EIA HTML history')
                a={pd.Timestamp(p):v for p,v in d.itertuples(index=False,name=None)}
                mismatches=[dict(period=str(p.date()),xls_value=a.get(p),html_value=numeric(v)[0]) for p,v in observations if a.get(p)!=numeric(v)[0]]
                (ROOT/'logs').mkdir(exist_ok=True)
                (ROOT/'logs'/f'{sid}_xls_html_comparison.json').write_text(json.dumps(dict(xls_rows=len(d),html_rows=len(observations),differences=mismatches),indent=2))
                m=hm
            for period,value in observations:
                token=str(value)
                value,status=numeric(value)
                period=pd.Timestamp(period).strftime('%Y-%m-%d' if freq=='W' else '%Y-%m')
                breaks=['2010-06-04','2023-06-02'] if product=='finished_motor_gasoline' and freq=='W' else (['2021-01'] if product=='total_petroleum' and freq=='M' else [])
                rows.append(dict(source='eia',series_id=sid,geography_id='US',geography_name='United States',measurement=product,source_title=title,definition='Disappearance from primary petroleum supply chain; '+('published total includes direct crude use' if product=='total_petroleum' and freq=='M' else 'products supplied'),measurement_type='products_supplied_proxy',period=period,frequency=freq,original_value=value,original_token=token,status_code=status,missingness_flag=status,original_unit='thousand_barrels/day',standardized_value=value/1000 if pd.notna(value) else None,standardized_unit='million_barrels/day',quality_code='',methodology_change_flag=period in breaks,release_date=release,release_precision='date' if release else 'unknown',release_information_scope='current_dataset_release_not_first_observation_release',**m))
    return pd.DataFrame(rows)
