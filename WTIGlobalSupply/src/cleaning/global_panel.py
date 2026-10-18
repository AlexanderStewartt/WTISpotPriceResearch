"""Canonical EIA country-month panel, separate aggregates and coverage diagnostics."""
import json
import numpy as np
import pandas as pd
from src.collectors.common import ROOT

DEFINITION='crude_plus_lease_condensate'
COLUMNS=['country_id','iso3','country_name','eia_entity_id','entity_type','period',
         'production_mbd','unit','original_value','original_unit','product_definition',
         'observation_type','source','source_series_id','retrieved_at','publication_date',
         'publication_date_scope','observation_release_date','observation_revision_date',
         'raw_path','raw_sha256','status','classification_note','source_geography_type',
         'source_data_flag_id','source_data_flag_description','geography_kind']
MISSING={'','--','-','na','n/a','null','none','nan'}

def numeric(value):
    if value is None or str(value).strip().lower() in MISSING: return np.nan
    try: parsed=float(value)
    except (TypeError,ValueError): raise ValueError('Unrecognized production numeric value; inspect raw locally') from None
    if not np.isfinite(parsed) or parsed<0: raise ValueError('Nonfinite/negative production value')
    return parsed

def explicit_date(row,fields):
    for field in fields:
        if row.get(field):
            value=str(row[field])
            # Parsing validates only. Retain supplied precision/timezone, never invent a date.
            pd.to_datetime(value,errors='raise')
            return value
    return ''

def normalize(records,inventory,config):
    lookup=inventory.set_index('eia_entity_id').to_dict('index')
    result=[]
    for row,meta in records:
        entity_id=str(row['countryRegionId'])
        entity=lookup[entity_id]
        original=row['value']
        number=numeric(original)
        if str(row.get('dataFlagId'))=='3' and pd.notna(number):
            raise ValueError('EIA out-of-lifetime flag has numeric value; requires review')
        period=row['period']
        entity_type=entity['entity_type']
        if entity_type=='country' and row.get('countryRegionTypeId')=='r':
            raise ValueError('Official EIA region classified as country')
        # Reviewed geographic lifetimes prevent adding predecessor/successor series together.
        if entity_type=='country' and ((entity.get('valid_from') and period<entity['valid_from']) or
                                      (entity.get('valid_to') and period>entity['valid_to'])):
            entity_type='outside_entity_lifetime'
        pub=explicit_date(row,['publicationDate','publication_date'])
        release=explicit_date(row,['releaseDate','release_date','releaseTime'])
        revision=explicit_date(row,['revisionDate','revision_date'])
        result.append({'country_id':entity['stable_id'],'iso3':entity['iso3'],
                       'country_name':entity['country_name'],'eia_entity_id':entity_id,
                       'entity_type':entity_type,'period':period,'production_mbd':number/1000,
                       'unit':'million_barrels_per_day','original_value':'' if original is None else str(original),
                       'original_unit':row['unit'],'product_definition':DEFINITION,
                       'observation_type':'production_estimate','source':'EIA International Energy Statistics',
                       'source_series_id':f"INTL.{config['product_id']}-{config['activity_id']}-{entity_id}-{config['unit_id']}.M",
                       'retrieved_at':meta['retrieved_at'],'publication_date':pub,
                       'publication_date_scope':'explicit_observation_field' if pub else 'not_supplied',
                       'observation_release_date':release,'observation_revision_date':revision,
                       'raw_path':meta['raw_path'],'raw_sha256':meta['sha256'],
                       'status':'outside_entity_lifetime' if str(row.get('dataFlagId'))=='3' else ('source_missing_value' if pd.isna(number) else 'observed'),
                       'source_geography_type':row.get('countryRegionTypeName',''),
                       'source_data_flag_id':str(row.get('dataFlagId') or ''),
                       'source_data_flag_description':row.get('dataFlagDescription') or '',
                       'geography_kind':entity.get('geography_kind','country_or_ISO_territory'),
                       'classification_note':entity['classification_note']})
    frame=pd.DataFrame(result,columns=COLUMNS)
    if frame.empty: raise ValueError('No API observations')
    if frame.duplicated(['country_id','period','product_definition']).any():
        raise ValueError('Canonical keys duplicated (including entity aliases)')
    return frame

def country_panel(observations,inventory,config):
    end=observations.period.max()
    months=pd.period_range(config['start'],end,freq='M').astype(str)
    countries=inventory[inventory.entity_type.eq('country')].copy()
    # Countries without any source observations still get documented coverage rows,
    # but not fabricated country-month observations in the panel.
    present=set(observations.loc[observations.entity_type.eq('country'),'country_id'])
    countries=countries[countries.stable_id.isin(present)]
    pieces=[]
    for entity in countries.to_dict('records'):
        source=observations[observations.country_id.eq(entity['stable_id']) & observations.entity_type.eq('country')].copy()
        grid=source.set_index('period').reindex(months)
        gap=grid.status.isna()
        template=source.iloc[0]
        for col in ['country_id','iso3','country_name','eia_entity_id','entity_type','unit',
                    'original_unit','product_definition','observation_type','source','source_series_id','classification_note','geography_kind','source_geography_type']:
            grid.loc[gap,col]=template[col]
        for col in ['original_value','retrieved_at','publication_date','observation_release_date',
                    'observation_revision_date','raw_path','raw_sha256','source_data_flag_id','source_data_flag_description']:
            grid.loc[gap,col]=''
        grid.loc[gap,'publication_date_scope']='not_supplied'
        for period in grid.index[gap]:
            if entity.get('valid_from') and period<entity['valid_from'] or entity.get('valid_to') and period>entity['valid_to']:
                flag='outside_entity_lifetime'
            elif period<source.period.min(): flag='leading_missing_month'
            elif period>source.period.max(): flag='trailing_missing_month'
            else: flag='internal_missing_month'
            grid.loc[period,'status']=flag
        # Retain provenance for supplied null lifetime rows, rather than making
        # them appear to be absent source months. Never import numeric excluded rows.
        lifetime=observations[observations.country_id.eq(entity['stable_id']) &
                              observations.entity_type.eq('outside_entity_lifetime')]
        for original_row in lifetime.to_dict('records'):
            if pd.notna(original_row['production_mbd']):
                raise ValueError('Numeric country observation outside reviewed lifetime')
            month=original_row['period']
            if month in grid.index and grid.loc[month,'status']=='outside_entity_lifetime':
                for col in ['original_value','retrieved_at','raw_path','raw_sha256',
                            'source_data_flag_id','source_data_flag_description']:
                    grid.loc[month,col]=original_row[col]
        grid.index.name='period'
        pieces.append(grid.reset_index()[COLUMNS])
    if not pieces: raise ValueError('No classified country observations; review entity inventory')
    panel=pd.concat(pieces,ignore_index=True).sort_values(['country_id','period'])
    coverage=[]
    for entity in inventory.to_dict('records'):
        if entity['entity_type']!='country': continue
        source=observations[observations.country_id.eq(entity['stable_id']) & observations.entity_type.eq('country')]
        part=panel[panel.country_id.eq(entity['stable_id'])]
        nonmissing=source[source.production_mbd.notna()]
        coverage.append({'country_id':entity['stable_id'],'iso3':entity['iso3'],
                         'country_name':entity['country_name'],'eia_entity_id':entity['eia_entity_id'],
                         'priority':entity['iso3'] in config['priority_iso3'],
                         'start':source.period.min() if len(source) else '',
                         'end':source.period.max() if len(source) else '',
                         'first_nonmissing':nonmissing.period.min() if len(nonmissing) else '',
                         'last_nonmissing':nonmissing.period.max() if len(nonmissing) else '',
                         'source_rows':len(source),'nonmissing_observations':len(nonmissing),
                         'panel_rows':len(part),'target_start':config['start'],'target_end':end,
                         'source_missing_values':int(source.production_mbd.isna().sum()),
                         'outside_entity_lifetime_months':int(part.status.eq('outside_entity_lifetime').sum()),
                         'unresolved_source_missing_values':int(source.status.eq('source_missing_value').sum()),
                         'internal_missing_months':int(part.status.eq('internal_missing_month').sum()),
                         'leading_missing_months':int(part.status.eq('leading_missing_month').sum()),
                         'trailing_missing_months':int(part.status.eq('trailing_missing_month').sum()),
                         'has_positive_production':bool(nonmissing.production_mbd.gt(0).any()),
                         'status':'observed' if len(source) else 'no_matching_monthly_series',
                         'product_definition':DEFINITION})
    # Explicitly report priority geographies absent from API metadata/response.
    known={row['iso3'] for row in coverage}
    import pycountry
    for iso3 in config['priority_iso3']:
        if iso3 not in known:
            coverage.append({'country_id':iso3,'iso3':iso3,'country_name':pycountry.countries.get(alpha_3=iso3).name,
                             'priority':True,'source_rows':0,'nonmissing_observations':0,'panel_rows':0,
                             'target_start':config['start'],'target_end':end,'has_positive_production':False,
                             'status':'absent_from_country_metadata_or_unclassified','product_definition':DEFINITION})
    return panel,pd.DataFrame(coverage)

def unusual_changes(panel,config):
    frame=panel.sort_values(['country_id','period']).copy()
    group=frame.groupby('country_id').production_mbd
    frame['prior_mbd']=group.shift(1)
    frame['change_mbd']=group.diff()
    frame['relative_change']=frame.change_mbd/frame.prior_mbd.replace(0,np.nan)
    large_absolute=frame.change_mbd.abs().ge(config['unusual_absolute_change_mbd'])
    large_relative=(frame.prior_mbd.ge(config['relative_change_minimum_prior_mbd']) &
                    frame.relative_change.abs().ge(config['unusual_relative_change']))
    flagged=frame[large_absolute | large_relative].copy()
    flagged['flag']='large_monthly_change_review_only'
    return flagged[['country_id','country_name','period','production_mbd','prior_mbd',
                    'change_mbd','relative_change','flag','source_series_id','raw_path']]

def reconcile(panel,observations,coverage,config):
    worlds=observations[observations.entity_type.eq('world')]
    if worlds.country_id.nunique()>1: raise ValueError('Multiple world totals; select matching canonical world series')
    monthly=panel.groupby('period').agg(collected_country_sum_mbd=('production_mbd',lambda s:s.sum(min_count=1)),
                                       countries_with_values=('production_mbd','count'))
    monthly['panel_country_count']=panel.country_id.nunique()
    monthly['countries_missing_values']=monthly.panel_country_count-monthly.countries_with_values
    monthly['entities_outside_statistical_lifetime']=panel.status.eq('outside_entity_lifetime').groupby(panel.period).sum()
    monthly['active_geographies_missing_values']=monthly.countries_missing_values-monthly.entities_outside_statistical_lifetime
    monthly['metadata_countries_without_series']=int(coverage.source_rows.fillna(0).eq(0).sum())
    excluded=observations[observations.entity_type.isin(['unclassified','historical_country_review'])]
    unresolved=excluded.groupby('period').agg(unclassified_entities=('country_id','nunique'),
                     excluded_entity_sum_mbd=('production_mbd',lambda s:s.sum(min_count=1)))
    monthly=monthly.join(unresolved).fillna({'unclassified_entities':0,'excluded_entity_sum_mbd':0})
    if len(worlds):
        monthly=monthly.join(worlds.set_index('period').production_mbd.rename('eia_world_mbd'))
    else: monthly['eia_world_mbd']=np.nan
    monthly['country_sum_minus_world_mbd']=monthly.collected_country_sum_mbd-monthly.eia_world_mbd
    monthly['relative_discrepancy']=monthly.country_sum_minus_world_mbd/monthly.eia_world_mbd.replace(0,np.nan)
    monthly['within_rounding_tolerance']=monthly.country_sum_minus_world_mbd.abs().le(config['world_reconciliation_tolerance_mbd'])
    monthly['sum_label']='collected-country sum (coverage unproven)'
    aligned=(monthly.active_geographies_missing_values.eq(0) & monthly.unclassified_entities.eq(0) &
             monthly.eia_world_mbd.notna() & monthly.within_rounding_tolerance)
    monthly.loc[aligned,'sum_label']='country sum reconciles to EIA world within configured tolerance'
    # Metadata-wide no-series entities are reported but may be nonproducers; their missing
    # production is never presumed zero, even if other series reconcile within tolerance.
    return monthly.reset_index()

def comparisons(panel,root=ROOT):
    definitions={
        'eia_us.csv':('USA','crude_plus_lease_condensate',{'PET.MCRFPUS2.M'}),
        'statcan_25100014.csv':('CAN','crude_only',{'25100014:v17948'}),
        'statcan_25100063.csv':('CAN','crude_only',{'25100063:v107757045'}),
        'cer.csv':('CAN','crude_and_equivalent_CER',{'CER:Canada:total:bpd:M'})}
    from src.cleaning.build import M3_PER_BARREL
    results=[]
    for filename,(iso3,definition,series) in definitions.items():
        path=root/'data/processed'/filename
        if not path.exists(): continue
        existing=pd.read_csv(path)
        existing=existing[existing.series_id.isin(series)].copy()
        days=pd.to_datetime(existing.period).dt.days_in_month
        existing['comparison_mbd']=pd.to_numeric(existing.value,errors='raise').astype(float)
        mask=existing.unit.eq('cubic_metres_per_month')
        existing.loc[mask,'comparison_mbd']/=M3_PER_BARREL*days[mask]*1e6
        mask=existing.unit.eq('barrels_per_month')
        existing.loc[mask,'comparison_mbd']/=days[mask]*1e6
        mask=existing.unit.eq('thousand_barrels_per_day')
        existing.loc[mask,'comparison_mbd']/=1000
        if not existing.unit.isin(['cubic_metres_per_month','barrels_per_month','thousand_barrels_per_day']).all():
            raise ValueError('Unknown comparison dataset units')
        canonical=panel[panel.iso3.eq(iso3)]
        joined=canonical[['country_id','period','production_mbd']].merge(existing[['period','comparison_mbd','series_id']],on='period')
        joined['comparison_file']=filename
        joined['comparison_definition']=definition
        joined['difference_mbd']=joined.production_mbd-joined.comparison_mbd
        joined['directly_comparable_definition']=definition==DEFINITION
        joined['interpretation']=('matching broad definition; source vintages may differ' if definition==DEFINITION else
                                 'different definitions/methodology; difference is not an error or adjustment factor')
        results.append(joined)
    columns=['country_id','period','production_mbd','comparison_mbd','series_id','comparison_file',
             'comparison_definition','difference_mbd','directly_comparable_definition','interpretation']
    return pd.concat(results,ignore_index=True) if results else pd.DataFrame(columns=columns)

def build(records,inventory,run,out=None):
    config=run['config']
    observations=normalize(records,inventory,config)
    if len(observations)!=run['reported_total']: raise ValueError('Normalized count differs from complete API count')
    panel,coverage=country_panel(observations,inventory,config)
    flags=unusual_changes(panel,config)
    world=reconcile(panel,observations,coverage,config)
    comparison=comparisons(panel)
    validate(panel,observations,run)
    out=out or ROOT/'data/processed'
    out.mkdir(parents=True,exist_ok=True)
    inventory.to_csv(out/'eia_global_entity_inventory.csv',index=False)
    artifacts={'global_country_month':panel,'global_country_coverage':coverage,
               'eia_global_aggregate_observations':observations[observations.entity_type.isin(['world','group'])],
               'eia_global_unclassified_observations':observations[~observations.entity_type.isin(['country','world','group'])],
               'global_production_changes_flagged':flags,'global_world_reconciliation':world,
               'global_us_canada_comparison':comparison}
    for name,frame in artifacts.items(): frame.to_csv(out/(name+'.csv'),index=False)
    summary={'status':'validated','source':'EIA International Energy Statistics',
             'product_definition':DEFINITION,'unit':'million_barrels_per_day',
             'start':config['start'],'latest_month':observations.period.max(),
             'countries_with_source_rows':int(coverage.source_rows.fillna(0).gt(0).sum()),
             'countries_with_positive_production':int(coverage.has_positive_production.fillna(False).sum()),
             'country_source_observations':int(observations.entity_type.eq('country').sum()),
             'country_nonmissing_observations':int(panel.production_mbd.notna().sum()),
             'country_panel_rows_including_gaps':len(panel),
             'country_missing_panel_values':int(panel.production_mbd.isna().sum()),
             'api_rows_including_aggregates':len(observations),'api_page_count':run['page_count'],
             'api_reported_total':run['reported_total'],'unclassified_source_rows':int(observations.entity_type.isin(['unclassified','historical_country_review']).sum()),
             'flagged_unusual_changes':len(flags),'world_months':int(world.eia_world_mbd.notna().sum()),
             'max_abs_country_world_discrepancy_mbd':float(world.country_sum_minus_world_mbd.abs().max()) if world.eia_world_mbd.notna().any() else None,
             'run_completed_at':run['completed_at'],'transactional_snapshot_guaranteed':False,
             'priority_gaps':coverage[coverage.priority.eq(True) &
                              (coverage.source_rows.fillna(0).eq(0) | coverage.source_missing_values.fillna(0).gt(0) |
                               coverage.internal_missing_months.fillna(0).gt(0) | coverage.leading_missing_months.fillna(0).gt(0) |
                               coverage.trailing_missing_months.fillna(0).gt(0))].fillna('').to_dict('records')}
    (out/'global_validation_summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False),encoding='utf-8')
    return artifacts,summary

def validate(panel,observations,run):
    required=['country_id','country_name','period','original_unit','product_definition','source_series_id']
    for col in required:
        if panel[col].isna().any() or panel[col].astype(str).eq('').any(): raise ValueError('Required panel field empty: '+col)
    if panel.duplicated(['country_id','period','product_definition']).any(): raise ValueError('Duplicate country-month')
    if not panel.entity_type.eq('country').all(): raise ValueError('Aggregate in country panel')
    if not panel.original_unit.eq('TBPD').all() or not panel.unit.eq('million_barrels_per_day').all(): raise ValueError('Mixed units')
    if not panel.product_definition.eq(DEFINITION).all() or not panel.observation_type.eq('production_estimate').all(): raise ValueError('Mixed product/type')
    if panel.production_mbd.dropna().lt(0).any(): raise ValueError('Negative production')
    for _,part in panel.groupby('country_id'):
        if len(part)!=len(pd.period_range(run['config']['start'],observations.period.max(),freq='M')):
            raise ValueError('Missing explicit monthly grid rows')
    sourced=panel.status.isin(['observed','source_missing_value']) | panel.raw_path.fillna('').ne('')
    for col in ['retrieved_at','raw_path','raw_sha256']:
        if panel.loc[sourced,col].isna().any() or panel.loc[sourced,col].eq('').any(): raise ValueError('Missing source provenance')
