"""Global mode of the EIA collector: verify metadata, preflight, then bulk pages.

No fallback definitions or national-source quantities are added to this panel.
"""
import hashlib
import json
import re
from datetime import datetime, timezone
import pandas as pd
import pycountry
import yaml
from src.collectors.common import Client, ROOT, pages, utc
from src.collectors.eia import key

def load_config():
    config=yaml.safe_load((ROOT/'config/eia_global.yaml').read_text(encoding='utf-8'))
    if config['api_root']!='https://api.eia.gov/v2/international/':
        raise ValueError('Global collector only supports the official EIA international endpoint')
    if config['unit_id']!='TBPD' or config['product_definition']!='crude_plus_lease_condensate':
        raise ValueError('This canonical panel requires TBPD crude including lease condensate')
    if not 1<=int(config['page_size'])<=5000:
        raise ValueError('EIA JSON page size must be between 1 and 5000')
    return config

def entities(facets, config):
    rows=[]
    for facet in facets:
        id,name=str(facet['id']),facet['name']
        iso=pycountry.countries.get(alpha_3=id)
        historical=pycountry.historic_countries.get(alpha_3=id)
        row={'eia_entity_id':id,'country_name':name,'stable_id':f'EIA:{id}',
             'iso3':'','entity_type':'unclassified','classification_note':'non-ISO ID requires review',
             'geography_kind':'country' if iso else 'noncanonical_entity',
             'valid_from':'','valid_to':''}
        if name.strip().lower() in {'world','world total','total world'}:
            row.update(entity_type='world',classification_note='official world facet name')
        elif iso:
            row.update(stable_id=iso.alpha_3,iso3=iso.alpha_3,entity_type='country',
                       classification_note='ISO3 geographic extraction entity (includes ISO territories)')
        elif historical:
            row.update(entity_type='historical_country_review',
                       classification_note='retired ISO code; successor/overlap review required before summing')
        elif re.search(r'\b(opec|oecd|europe|africa|asia|americas|america|european union|eurasia|middle east|total|region|other countries)\b',name,re.I):
            row.update(entity_type='group',classification_note='non-ISO aggregate name; never add to countries')
        override=config.get('entity_overrides',{}).get(id)
        if override:
            if override['entity_type'] not in {'country','world','group','unclassified','historical_entity','territory_excluded','duplicate_country_alias','initialization_placeholder'}:
                raise ValueError('Unsupported entity override type')
            if not override.get('note'):
                raise ValueError('Entity overrides require a documented review note')
            row.update({k:v for k,v in override.items() if k!='note'})
            row['classification_note']=override['note']
        rows.append(row)
    result=pd.DataFrame(rows)
    if result.eia_entity_id.duplicated().any(): raise ValueError('Duplicate geographic facets')
    country=result[result.entity_type.eq('country')]
    if country.stable_id.duplicated().any():
        raise ValueError('Multiple EIA IDs map to same country; select one canonical series explicitly')
    return result

def verify_metadata(client, config, api_key):
    root=config['api_root']
    body,meta=client.get(root,{'api_key':api_key})
    payload=json.loads(body)
    if 'error' in payload: raise ValueError('EIA metadata error; inspect ignored raw file locally')
    response=payload['response']
    frequencies={f['id'] for f in response.get('frequency',[])}
    if 'monthly' not in frequencies or 'value' not in response.get('data',{}):
        raise ValueError('EIA international metadata does not confirm monthly value data')
    ids={f['id'] for f in response.get('facets',[])}
    required={'productId','activityId','unit','countryRegionId'}
    if not required.issubset(ids): raise ValueError('EIA international facet schema changed')
    inventory={}
    references=[meta]
    # Constrain geographical discovery by the selected product/activity/unit.
    # Returned country facets therefore identify responsive entities where EIA supports filtering.
    for facet in sorted(required):
        values=[]
        query={'api_key':api_key}
        if facet=='countryRegionId':
            query.update({'facets[productId][]':config['product_id'],
                          'facets[activityId][]':config['activity_id'],
                          'facets[unit][]':config['unit_id']})
        for batch,ref in pages(client,root+'facet/'+facet+'/',query,facets=True):
            values.extend(batch)
            references.append(ref)
        if len({str(v['id']) for v in values})!=len(values):
            raise ValueError('Duplicate facets suggest incomplete/unstable metadata pagination')
        inventory[facet]=values
    checks=[('productId',config['product_id'],r'crude.*lease.*condensate'),
            ('activityId',config['activity_id'],r'production'),
            ('unit',config['unit_id'],r'thousand.*barrel.*day')]
    selected={}
    for facet,id,pattern in checks:
        match=next((f for f in inventory[facet] if str(f['id'])==str(id)),None)
        if not match or not re.search(pattern,match['name'],re.I):
            raise ValueError(f'Official metadata did not confirm selected {facet}; no bulk download')
        selected[facet]=match
    entity_table=entities(inventory['countryRegionId'],config)
    # Save a credential-free, reviewable source plan before downloading production.
    out=ROOT/'data/processed'
    entity_table.to_csv(out/'eia_global_entity_inventory.csv',index=False)
    safe={'endpoint':root+'data/','selection':selected,'frequency':'monthly',
          'start':config['start'],'expected_country_coverage':'to be verified by observations',
          'product_definition':config['product_definition'],'metadata_raw_references':references,
          'entity_classification':'ISO geographic entities; non-ISO codes retained separately'}
    (out/'eia_global_source_plan.json').write_text(json.dumps(safe,indent=2),encoding='utf-8')
    return entity_table,safe

def query(config, api_key):
    return {'api_key':api_key,'frequency':'monthly','data[0]':'value','start':config['start'],
            'facets[productId][]':config['product_id'],
            'facets[activityId][]':config['activity_id'],'facets[unit][]':config['unit_id'],
            'sort[0][column]':'period','sort[0][direction]':'asc',
            'sort[1][column]':'countryRegionId','sort[1][direction]':'asc'}

def check_data(rows,config,seen=None,last=None):
    seen=seen if seen is not None else set()
    current_month=datetime.now(timezone.utc).strftime('%Y-%m')
    for row in rows:
        required=['period','countryRegionId','productId','activityId','unit','value']
        if any(c not in row for c in required): raise ValueError('Required API fields missing')
        if not re.fullmatch(r'\d{4}-\d{2}',str(row['period'])):
            raise ValueError('Non-monthly period returned')
        pd.Period(row['period'],freq='M')
        if row['period']<config['start'] or row['period']>current_month:
            raise ValueError('Out-of-window/future observation returned')
        if str(row['productId'])!=str(config['product_id']) or str(row['activityId'])!=str(config['activity_id']) or row['unit']!=config['unit_id']:
            raise ValueError('Mixed product/activity/unit; no silent substitution')
        identity=(row['period'],str(row['countryRegionId']))
        if identity in seen: raise ValueError('Duplicate across API pages; completeness not established')
        if last is not None and identity<last:
            raise ValueError('Unstable page ordering; restart with --refresh')
        seen.add(identity)
        last=identity
    return last

def collect(refresh=False):
    api_key=key() # Never print or put the key in the run manifest.
    config=load_config()
    client=Client('eia_global',refresh)
    entity_table,plan=verify_metadata(client,config,api_key)
    print('EIA metadata verified: monthly crude including lease condensate, TBPD.',flush=True)
    params=query(config,api_key)
    preflight=dict(params,**{'facets[countryRegionId][0]':'USA',
                            'facets[countryRegionId][1]':'CAN','offset':0,'length':5000})
    body,ref=client.get(config['api_root']+'data/',preflight)
    payload=json.loads(body)
    if 'error' in payload: raise ValueError('EIA preflight error; bulk request not made')
    sample=payload['response']['data']
    if not sample: raise ValueError('No U.S./Canada preflight observations')
    if not {str(r['countryRegionId']) for r in sample}.issubset({'USA','CAN'}):
        raise ValueError('Preflight country filtering ignored')
    if int(payload['response']['total'])!=len(sample):
        raise ValueError('U.S./Canada preflight exceeds single-page bound; inspect before bulk collection')
    if payload['response'].get('frequency')!='monthly':
        raise ValueError('Preflight frequency mismatch')
    check_data(sample,config)
    print(f'U.S./Canada preflight verified: {len(sample):,} source rows. Downloading all responsive geographies.',flush=True)
    from src.cleaning.global_panel import numeric
    coverage=[]
    for country in ['USA','CAN']:
        country_rows=[r for r in sample if r['countryRegionId']==country]
        periods={r['period'] for r in country_rows}
        if not periods:
            coverage.append({'country':country,'status':'no_matching_monthly_series','rows':0})
            continue
        start,end=min(periods),max(periods)
        coverage.append({'country':country,'status':'monthly_history_verified','rows':len(country_rows),
                         'start':start,'end':end,
                         'internal_missing_months':len(set(pd.period_range(start,end,freq='M').astype(str))-periods),
                         'source_missing_values':sum(pd.isna(numeric(r['value'])) for r in country_rows)})
    # Report available metadata/coverage from a source API, not undocumented substitutes.
    (ROOT/'data/processed/eia_global_preflight.json').write_text(json.dumps({
        'rows_checked':len(sample),'responsive_rows':payload['response']['total'],'country_coverage':coverage,
        'min_sample_month':min(r['period'] for r in sample),
        'max_sample_month':max(r['period'] for r in sample),'raw_reference':ref},indent=2))
    references=[]
    records=[]
    seen=set()
    last=None
    for rows,meta in pages(client,config['api_root']+'data/',params,page_size=config['page_size']):
        last=check_data(rows,config,seen,last)
        payload=json.loads((ROOT/meta['raw_path']).read_bytes())
        response=payload['response']
        if response.get('frequency')!='monthly': raise ValueError('API did not confirm monthly frequency')
        # Filter echoes can reveal ignored selectors; data fields are checked regardless.
        echo=payload.get('request',{}).get('params',{})
        if echo.get('frequency','monthly')!='monthly': raise ValueError('API frequency echo mismatch')
        for facet,expected in [('productId',config['product_id']),('activityId',config['activity_id']),('unit',config['unit_id'])]:
            echoed=echo.get('facets',{}).get(facet)
            if echoed is not None and {str(v) for v in (echoed if isinstance(echoed,list) else [echoed])}!={str(expected)}:
                raise ValueError('API facet echo mismatch')
        references.append(dict(meta,rows=len(rows),reported_total=int(response['total'])))
        records.extend((r,meta) for r in rows)
        if len(references)==1 or len(references)%5==0 or len(records)==references[0]['reported_total']:
            print(f"EIA download: {len(records):,}/{references[0]['reported_total']:,} rows across {len(references)} pages.",flush=True)
    if not records: raise ValueError('No monthly production observations')
    unknown={str(r['countryRegionId']) for r,_ in records}-set(entity_table.eia_entity_id)
    if unknown: raise ValueError('Data contains entities absent from facet inventory; refresh metadata')
    run={'status':'collected','completed_at':utc(),'config':config,'source_plan':plan,
         'entity_inventory':entity_table.to_dict('records'),
         'preflight_reference':ref,'pages':references,'reported_total':references[0]['reported_total'],
         'downloaded_rows':len(records),'page_count':len(references),
         'transactional_snapshot_guaranteed':False}
    # Commit the complete run pointer only after every page check succeeds.
    folder=ROOT/'data/raw/eia_global'
    manifest=folder/('run_'+pd.Timestamp(run['completed_at']).strftime('%Y%m%dT%H%M%S%f')+'.json')
    manifest.write_text(json.dumps(run,indent=2),encoding='utf-8')
    run['run_manifest']=manifest.relative_to(ROOT).as_posix()
    (ROOT/'data/processed/eia_global_run.json').write_text(json.dumps(run,indent=2),encoding='utf-8')
    return records,entity_table,run

def replay():
    run=json.loads((ROOT/'data/processed/eia_global_run.json').read_text(encoding='utf-8'))
    inventory=pd.DataFrame(run['entity_inventory'])
    records=[]
    seen=set()
    last=None
    for meta in run['pages']:
        body=(ROOT/meta['raw_path']).read_bytes()
        if hashlib.sha256(body).hexdigest()!=meta['sha256']: raise ValueError('Raw payload checksum mismatch')
        payload=json.loads(body)
        rows=payload['response']['data']
        if len(rows)!=meta['rows'] or int(payload['response']['total'])!=run['reported_total']:
            raise ValueError('Run manifest and raw API counts disagree')
        last=check_data(rows,run['config'],seen,last)
        records.extend((r,meta) for r in rows)
    if len(records)!=run['reported_total']: raise ValueError('Offline pagination completeness failure')
    # Query selection stays fixed; geography review is a cleaning revision.
    current=load_config()
    run['config']=dict(run['config'],entity_overrides=current.get('entity_overrides',{}))
    inventory=entities([{'id':x['eia_entity_id'],'name':x['country_name']} for x in run['entity_inventory']],run['config'])
    return records,inventory,run
