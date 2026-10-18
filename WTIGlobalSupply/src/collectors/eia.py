"""EIA official API plus key-free U.S. XLS history. No international expansion by default."""
import argparse
import io
import json
import os
import re
import pandas as pd
from bs4 import BeautifulSoup
from src.collectors.common import Client, pages, ROOT
from src.cleaning.schema import record, save

US_URL = 'https://www.eia.gov/dnav/pet/hist_xls/MCRFPUS2m.xls'
US_PAGE = 'https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=MCRFPUS2&f=M'
API = 'https://api.eia.gov/v2/'

def us_xls(client):
    landing, _ = client.get(US_PAGE, suffix='.html')
    text = BeautifulSoup(landing, 'html.parser').get_text(' ', strip=True)
    match = re.search(r'Release Date:\s*(\d+/\d+/\d+)', text)
    released = pd.to_datetime(match.group(1)).date().isoformat() if match else ''
    body, meta = client.get(US_URL, suffix='.xls')
    df = pd.read_excel(io.BytesIO(body), sheet_name='Data 1', header=2)
    if len(df.columns) != 2 or 'Thousand Barrels per Day' not in str(df.columns[1]):
        raise ValueError('Unexpected EIA XLS layout/units')
    rows = []
    for period, value in df.itertuples(index=False, name=None):
        rows.append(record(meta, country_code='USA',country='United States',period=period,
                           value=value,unit='thousand_barrels_per_day',
                           product_definition='crude_plus_lease_condensate',source='EIA',
                           series_id='PET.MCRFPUS2.M',series_name=str(df.columns[1]),
                           source_release_date=released,source_unit='thousand barrels/day',
                           source_value=value,transformation='none'))
    return save(rows,'eia_us')

def key():
    value = os.environ.get('EIA_API_KEY','').strip()
    if not value:
        from dotenv import dotenv_values
        # Resolve against the project, not whichever directory launched Python.
        # Read only the real, ignored .env; never use the committed example.
        local = dotenv_values(ROOT/'.env',encoding='utf-8-sig',interpolate=False)
        value = (local.get('EIA_API_KEY') or '').strip()
    if not value:
        raise RuntimeError('EIA_API_KEY unavailable in environment or project .env. See README setup; no authenticated API request made.')
    return value

def metadata(client, prepare=False):
    params = {'api_key':key()}
    body, _ = client.get(API+'international/',params)
    response = json.loads(body)['response']
    # Display only source schema fields, never echoed request credentials.
    print(json.dumps({k: response.get(k) for k in ['name','frequency','facets','data']}, indent=2))
    inventory={}
    for facet in response.get('facets',[]):
        rows = []
        for data, _ in pages(client,API+'international/facet/'+facet['id']+'/',params,facets=True):
            rows.extend(data)
        print(json.dumps({'facet':facet['id'],'values':rows},indent=2))
        inventory[facet['id']]={str(d['id']):d['name'] for d in rows}
    if prepare:
        import yaml
        expected={'productId':{'57':r'crude.*condensate'},'activityId':{'1':r'production'},
                  'unit':{'TBPD':r'thousand.*barrel.*day'},
                  'countryRegionId':{'USA':r'united states','CAN':r'canada'}}
        facets={}
        for facet,ids in expected.items():
            facets[facet]=[]
            for id,pattern in ids.items():
                name=inventory.get(facet,{}).get(id,'')
                if not re.search(pattern,name,re.I):
                    raise ValueError(f'Live metadata did not confirm expected {facet} {id}; inspect before collection')
                facets[facet].append({'id':id,'name':name})
        config={'metadata_verified':True,'start':'2000-01',
                'product_definition':'crude_plus_lease_condensate','unit':'thousand_barrels_per_day',
                'facets':facets,'countries':{'USA':{'iso3':'USA','name':'United States'},
                                          'CAN':{'iso3':'CAN','name':'Canada'}}}
        (ROOT/'config/eia_international.yaml').write_text(yaml.safe_dump(config,sort_keys=False),encoding='utf-8')
        print('Prepared verified U.S./Canada selection config; no production downloaded by metadata mode')

def api_us(client):
    rows = []
    params = {'api_key':key(),'frequency':'monthly','data[0]':'value',
              'facets[duoarea][]':'NUS','facets[product][]':'EPC0','facets[process][]':'FPF',
              'facets[series][]':'MCRFPUS2',
              'sort[0][column]':'period','sort[0][direction]':'asc'}
    for data, meta in pages(client,API+'petroleum/crd/crpdn/data/',params):
        for d in data:
            units = d.get('units',d.get('value-units',''))
            if units.upper() != 'MBBL/D' and not ('thousand' in units.lower() and 'barrels' in units.lower() and 'day' in units.lower()):
                raise ValueError('Unexpected U.S. API units')
            rows.append(record(meta,country_code='USA',country='United States',period=d['period'],
                               value=d['value'],unit='thousand_barrels_per_day',
                               product_definition='crude_plus_lease_condensate',source='EIA',
                               series_id='PET.MCRFPUS2.M',series_name='U.S. field production',
                               source_unit=units,source_value=d['value'],transformation='none'))
    return save(rows,'eia_us_api')

def international(client, selections):
    """Explicit facet selection after metadata review, not guessed numeric IDs."""
    import yaml
    config = yaml.safe_load(open(selections,encoding='utf-8'))
    params = {'api_key':key(),'frequency':'monthly','data[0]':'value','start':config.get('start','2000-01'),
              'sort[0][column]':'period','sort[0][direction]':'asc',
              'sort[1][column]':'countryRegionId','sort[1][direction]':'asc'}
    if not config.get('metadata_verified'):
        raise ValueError('Review live facet metadata and set metadata_verified before collection')
    # Validate every configured ID and description against official facet metadata.
    for facet, selections in config['facets'].items():
        available = {}
        for data, _ in pages(client,API+'international/facet/'+facet+'/',{'api_key':key()},facets=True):
            available.update({str(d['id']):d['name'] for d in data})
        for index, selection in enumerate(selections):
            if available.get(str(selection['id'])) != selection['name']:
                raise ValueError('Configured facet does not match live EIA metadata')
            params[f'facets[{facet}][{index}]'] = selection['id']
    rows = []
    if set(config['facets']) != {'countryRegionId','activityId','productId','unit'}:
        raise ValueError('Explicit country, activity, product and unit selections required')
    if len(config['facets']['activityId']) != 1 or len(config['facets']['productId']) != 1 or len(config['facets']['unit']) != 1:
        raise ValueError('One product/activity/unit per comparable dataset')
    if config['product_definition'] != 'crude_plus_lease_condensate' or config['unit'] != 'thousand_barrels_per_day':
        raise ValueError('This stage selects crude plus lease condensate in thousand barrels/day')
    for data, meta in pages(client,API+'international/data/',params):
        for d in data:
            if str(d['productId']) != '57' or str(d['activityId']) != '1' or d['unit'] != 'TBPD':
                raise ValueError('Unexpected international product/activity/unit')
            country = config['countries'][str(d['countryRegionId'])]
            if d['period'] < config.get('start','2000-01'):
                continue
            rows.append(record(meta,country_code=country['iso3'],country=country['name'],
                               period=d['period'],value=d['value'],unit=config['unit'],
                               product_definition=config['product_definition'],source='EIA',
                               series_id=f"INTL:{d['countryRegionId']}:{d['productId']}:{d['activityId']}:{d['unit']}:M",
                               series_name=d.get('productName',''),source_unit=d['unit'],
                               source_value=d['value'],transformation='none'))
    return save(rows,'eia_international')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode',choices=['us-xls','us-api','metadata','international','global'])
    parser.add_argument('--refresh',action='store_true')
    parser.add_argument('--selections',default='config/eia_international.yaml')
    parser.add_argument('--prepare-config',action='store_true')
    args = parser.parse_args()
    client = Client('eia',args.refresh)
    try:
        if args.mode == 'global':
            from src.pipeline import global_run
            global_run(refresh=args.refresh)
        elif args.mode == 'international': international(client,args.selections)
        elif args.mode == 'metadata': metadata(client,args.prepare_config)
        else: {'us-xls':us_xls,'us-api':api_us}[args.mode](client)
    except (RuntimeError,ValueError) as exc:
        parser.exit(1,str(exc)+'\n')
