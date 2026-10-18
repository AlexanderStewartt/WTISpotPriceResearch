import re,calendar
import pandas as pd
from bs4 import BeautifulSoup
from .common import fetch,ROOT
from src.cleaning.units import numeric,rate
INDEX='https://www.transtats.bts.gov/fuel.asp'
def collect(offline=False,refresh=False):
    p,m=fetch('bts',INDEX,offline,refresh)
    soup=BeautifulSoup(p.read_bytes(),'html.parser')
    select=soup.find('select',{'name':'Carrier'})
    if select is None: raise ValueError('BTS carrier form unavailable')
    carrier=select.find('option')['value']
    p,m=fetch('bts','https://www.transtats.bts.gov/fuel.asp?20=E',offline,refresh,data={'Carrier':carrier,'Service':'Nyy'})
    soup=BeautifulSoup(p.read_bytes(),'html.parser'); text=soup.get_text(' ',strip=True)
    if 'All Service' not in text or 'million' not in text.lower(): raise ValueError('BTS units or service scope unverified')
    update=re.search(r'F41 Schedule P12A as of\s+(\d+/\d+/\d+)',text)
    rows=[]; reconciliation=[]
    for tr in soup.find_all('tr'):
        cells=[c.get_text(' ',strip=True) for c in tr.find_all(['td','th'],recursive=False)]
        if len(cells)!=11 or not re.fullmatch(r'\d{4}',cells[0]) or cells[1] not in list(calendar.month_name): continue
        period=cells[0]+'-'+str(list(calendar.month_name).index(cells[1])).zfill(2)
        vals=[]
        for scope,index in [('domestic',2),('international',5),('total',8)]:
            value,status=numeric(cells[index]); vals.append(value)
            rows.append(dict(source='bts',series_id='P12A.all_carriers.all_service.'+scope,geography_id='US_CARRIERS',geography_name='Reporting U.S. air carriers',measurement='airline_fuel_consumption_'+scope,definition='F41 P12A reporting U.S. carriers with annual operating revenues over $20 million; all service; '+scope+' operations; international is not exclusively U.S. territorial consumption',measurement_type='reported_demand',period=period,frequency='M',original_value=value,original_unit='million_US_gallons',standardized_value=rate(value*1e6,'gallons',period) if value is not None else None,standardized_unit='million_barrels/day',quality_code='',status_code=status,missingness_flag=status,database_update=pd.to_datetime(update.group(1)).strftime('%Y-%m-%d') if update else '',database_update_precision='date',**m))
        if all(v is not None for v in vals):
            difference=vals[2]-vals[0]-vals[1]
            reconciliation.append(dict(period=period,domestic=vals[0],international=vals[1],total=vals[2],total_minus_components=difference,review=abs(difference)>.21))
            if abs(difference)>max(1,abs(vals[2])*.01): raise ValueError('Material BTS component reconciliation failure '+period)
    d=pd.DataFrame(rows)
    if d.empty or d.period.min()!='2000-01': raise ValueError('Incomplete BTS history')
    (ROOT/'logs').mkdir(exist_ok=True)
    pd.DataFrame(reconciliation).to_csv(ROOT/'logs/bts_component_reconciliation.csv',index=False)
    # Status comes only from the downloaded report's explicit preliminary interval.
    interval=re.search(r'\*?([A-Za-z]+)\s*-\s*([A-Za-z]+)\s+(\d{4}) data are preliminary',text)
    if interval:
        start=interval[3]+'-'+str(list(calendar.month_name).index(interval[1])).zfill(2)
        end=interval[3]+'-'+str(list(calendar.month_name).index(interval[2])).zfill(2)
        d.loc[d.period.between(start,end),'quality_code']='preliminary'
    return d
