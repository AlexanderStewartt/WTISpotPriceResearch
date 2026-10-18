import json
import pandas as pd
import pycountry
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from .common import fetch,ROOT
from src.cleaning.units import numeric,rate
INDEX='https://www.jodidata.org/oil/database/data-downloads.aspx'
PRODUCTS={'TOTPRODS':'total_oil_products_including_direct_use','GASOLINE':'motor_and_aviation_gasoline','GASDIES':'gas_diesel_oil','JETKERO':'kerosene_type_jet_fuel','KEROSENE':'total_kerosenes'}
BREAKS={'CN':['2004-01','2015-01','2020-10'],'FR':['2017-01'],'CA':['2016-01','2019-01'],'US':['2014-01'],'IN':['2020-05'],'GB':['2013-01'],'KR':['2015-03']}
def country_notes(offline,refresh):
    p,m=fetch('jodi','https://www.jodidata.org/_resources/files/downloads/oil-data/jodi-oil-country-note.xlsx',offline,refresh)
    notes=[]
    for sheet,d in pd.read_excel(p,sheet_name=None).items():
        if sheet=='Country names': continue
        for row in d.itertuples(index=False,name=None):
            if len(row)>=3 and pd.notna(row[0]): notes.append(dict(geography_id=str(row[0]),note_type=str(row[1]),note=str(row[2]),organization=sheet,raw_file=m['raw_file'],sha256=m['sha256']))
    n=pd.DataFrame(notes); (ROOT/'notes').mkdir(exist_ok=True); n.to_csv(ROOT/'notes/jodi_country_notes.csv',index=False)
    return n
def collect(offline=False,refresh=False,pilot=False):
    notes=country_notes(offline,refresh)
    note_map=notes.groupby('geography_id').note.apply(lambda x:' '.join(x)).to_dict()
    for url in ['https://www.jodidata.org/_resources/files/downloads/manuals/jodi-oil-2nd-manual.pdf','https://www.jodidata.org/_resources/files/downloads/oil-data/jodi-oil-wdb-item-names-ver2017.pdf','https://www.jodidata.org/oil/support/definitions.aspx','https://www.jodidata.org/oil/participants/participation-assessment.aspx','https://www.jodidata.org/oil/support/user-guide/assessments.aspx']:
        fetch('jodi',url,offline,refresh)
    p,m=fetch('jodi',INDEX,offline,refresh)
    links={}
    for a in BeautifulSoup(p.read_bytes(),'html.parser').find_all('a',href=True):
        if '/secondary/' in a['href'] and a.text.strip().isdigit(): links[int(a.text.strip())]=urljoin(INDEX,a['href'])
    if not links or min(links)!=2002: raise ValueError('JODI annual download index changed')
    if sorted(links)!=list(range(2002,max(links)+1)): raise ValueError('Missing JODI annual partition link')
    years=[2025] if pilot else sorted(links)
    rows=[]; counts=[]
    for year in years:
        p,m=fetch('jodi',links[year],offline,refresh)
        d=pd.read_csv(p,dtype=str,keep_default_na=False)
        expected=['REF_AREA','TIME_PERIOD','ENERGY_PRODUCT','FLOW_BREAKDOWN','UNIT_MEASURE','OBS_VALUE','ASSESSMENT_CODE']
        if list(d.columns)!=expected: raise ValueError('Unexpected JODI CSV schema')
        if not d.TIME_PERIOD.str.startswith(str(year)).all(): raise ValueError('Wrong annual partition')
        d=d[d.FLOW_BREAKDOWN.eq('TOTDEMO') & d.ENERGY_PRODUCT.isin(PRODUCTS) & d.UNIT_MEASURE.isin(['KBD','KTONS'])]
        if pilot: d=d[d.REF_AREA.isin(['CN','IN','US','JP','DE','CA'])]
        if d.duplicated(expected[:5]).any(): raise ValueError('Duplicate raw JODI keys')
        counts.append(dict(year=year,selected_rows=len(d),geographies=d.REF_AREA.nunique(),raw_file=m['raw_file']))
        for r in d.itertuples(index=False):
            value,status=numeric(r.OBS_VALUE,source='jodi')
            c=pycountry.countries.get(alpha_2=r.REF_AREA)
            text=note_map.get(r.REF_AREA,'')
            apparent=r.REF_AREA=='CN'
            definition='JODI TOTDEMO; includes refinery fuel and international bunkers; total includes direct crude/NGL/other use; biofuels included where reported; consult country notes'
            rows.append(dict(source='jodi',series_id=f'{r.ENERGY_PRODUCT}.TOTDEMO.{r.UNIT_MEASURE}',geography_id=r.REF_AREA,geography_name=c.name if c else r.REF_AREA,measurement=PRODUCTS[r.ENERGY_PRODUCT],definition=definition,measurement_type='apparent_consumption' if apparent else 'reported_demand',country_notes_ref='notes/jodi_country_notes.csv#'+r.REF_AREA,country_notes_available=bool(text),period=r.TIME_PERIOD,frequency='M',original_value=value,original_token=r.OBS_VALUE,original_unit=r.UNIT_MEASURE,standardized_value=rate(value,r.UNIT_MEASURE,r.TIME_PERIOD),standardized_unit='million_barrels/day' if r.UNIT_MEASURE=='KBD' else '',quality_code=r.ASSESSMENT_CODE,status_code=status,missingness_flag=status,methodology_change_flag=r.TIME_PERIOD in BREAKS.get(r.REF_AREA,[]),**m))
        print(f'JODI {year}: {len(d)} selected rows',flush=True)
    (ROOT/'logs').mkdir(exist_ok=True); (ROOT/'logs/jodi_download_completeness.json').write_text(json.dumps(counts,indent=2))
    return pd.DataFrame(rows)
