import argparse
import io
import pandas as pd
from src.collectors.common import Client
from src.cleaning.schema import record,save

URL='https://www.cer-rec.gc.ca/open/energy/estimated-monthly-production-of-crude-oil-by-province.csv'
DICTIONARY='https://www.cer-rec.gc.ca/open/energy/estimated-monthly-production-of-crude-oil-by-province-data-dictionary.csv'

def collect(client,inspect=False):
    dictionary,_=client.get(DICTIONARY,suffix='.csv')
    body,meta=client.get(URL,suffix='.csv')
    df=pd.read_csv(io.BytesIO(body),encoding='utf-8-sig')
    if inspect:
        print(dictionary.decode('cp1252'))
        print(df.head(8).to_string(index=False))
        print('Columns:',list(df.columns))
        for col in df.columns:
            if df[col].nunique() < 60: print(col,df[col].dropna().unique().tolist())
        return
    if list(df.columns) != ['Date','Unit','Region','Type','Value']:
        raise ValueError('Unexpected CER schema')
    selected=df[df.Unit.eq('Barrels per day')].copy()
    selected['normalized_type']=selected.Type.str.strip().str.lower()
    components=selected[selected.Region.ne('Canada') & ~selected.normalized_type.isin(['mined bitumen','in situ bitumen'])]
    sums=components.groupby('Date').Value.sum()
    totals=selected[selected.Region.eq('Canada')].set_index('Date').Value
    # Printed CSV components and national totals are independently rounded.
    if (sums-totals).abs().max() > 1:
        raise ValueError('CER provincial components fail national reconciliation (1 barrel/day tolerance)')
    regions={'NL':'Newfoundland and Labrador','ON':'Ontario','NB':'New Brunswick',
             'MB':'Manitoba','NWT':'Northwest Territories','SK':'Saskatchewan',
             'AB':'Alberta','BC':'British Columbia','NS':'Nova Scotia','Canada':'Canada'}
    rows=[]
    for _,d in selected.iterrows():
        label=d.normalized_type
        definition='crude_and_equivalent_CER' if label=='total' else 'component:'+label
        rows.append(record(meta,country_code='CAN',country='Canada',region_code=d.Region,
                           region=regions[d.Region],period=pd.to_datetime(d.Date,format='%m/%d/%Y'),
                           value=d.Value/1000,unit='thousand_barrels_per_day',
                           product_definition=definition,source='CER',
                           series_id=f'CER:{d.Region}:{label}:bpd:M',series_name=d.Type,
                           source_unit=d.Unit,source_value=d.Value,
                           transformation='divide barrels/day by 1000; type strip/lower for ID',
                           definition_break='condensate coverage not proven equivalent to EIA lease condensate'))
    return save(rows,'cer')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--inspect',action='store_true')
    p.add_argument('--refresh',action='store_true')
    a=p.parse_args()
    collect(Client('cer',a.refresh),a.inspect)
