"""Reproducible diagnostics from saved raw data; never correct values to match totals."""
import hashlib
import json
import pandas as pd
import yaml
from src.collectors.common import ROOT
from src.cleaning.global_panel import normalize, country_panel, reconcile

def review(records, inventory, run, artifacts):
    out=ROOT/'data/processed'
    panel=artifacts['global_country_month']
    obs=normalize(records,inventory,run['config'])
    alias_checks=[]
    for entity in inventory.to_dict('records'):
        if entity['entity_type']!='duplicate_country_alias': continue
        alias=obs[obs.eia_entity_id.eq(entity['eia_entity_id'])][['period','production_mbd']]
        canonical=obs[obs.eia_entity_id.eq(entity['canonical_entity'])][['period','production_mbd']]
        joined=alias.merge(canonical,on='period',how='outer',suffixes=('_alias','_canonical'),indicator=True)
        equal=joined.production_mbd_alias.eq(joined.production_mbd_canonical) | (joined.production_mbd_alias.isna() & joined.production_mbd_canonical.isna())
        if not joined['_merge'].eq('both').all() or not equal.all():
            raise ValueError('Reviewed country alias no longer matches canonical source; investigate geography')
        alias_checks.append({'alias':entity['eia_entity_id'],'canonical':entity['canonical_entity'],'months_verified':len(joined),'exactly_equal':True})
    pd.DataFrame(alias_checks).to_csv(out/'quality_alias_verification.csv',index=False)
    original=json.loads((out/'eia_global_run.json').read_text(encoding='utf-8'))
    old_inventory=pd.DataFrame(original['entity_inventory'])
    old_obs=normalize(records,old_inventory,original['config'])
    old_panel,old_coverage=country_panel(old_obs,old_inventory,original['config'])
    before=reconcile(old_panel,old_obs,old_coverage,original['config'])
    after=artifacts['global_world_reconciliation'].copy()
    before_after=after.merge(before[['period','country_sum_minus_world_mbd']],on='period',suffixes=('_after','_before'))
    before_after['classification_change_mbd']=before_after.country_sum_minus_world_mbd_after-before_after.country_sum_minus_world_mbd_before
    before_after['material_discrepancy']=before_after.country_sum_minus_world_mbd_after.abs().gt(run['config']['world_reconciliation_tolerance_mbd'])
    before_after.to_csv(out/'quality_world_before_after.csv',index=False)
    before_after[before_after.material_discrepancy].assign(abs_residual=lambda x:x.country_sum_minus_world_mbd_after.abs()).sort_values('abs_residual',ascending=False).to_csv(out/'quality_world_material_months.csv',index=False)

    members=yaml.safe_load((ROOT/'config/quality_regions.yaml').read_text())['members']
    assignments={id:region for region,ids in members.items() for id in ids}
    positive=set(obs.loc[obs.entity_type.eq('country') & obs.production_mbd.gt(0),'eia_entity_id'])
    unmapped=sorted(positive-set(assignments))
    if unmapped: raise ValueError('Positive producer missing diagnostic region mapping; update documented mapping')
    regional=[]
    for region,ids in members.items():
        selected=obs[obs.entity_type.eq('country') & obs.eia_entity_id.isin(ids)]
        sums=selected.groupby('period').production_mbd.sum(min_count=1)
        published=obs[obs.eia_entity_id.eq(region)].set_index('period').production_mbd
        d=pd.DataFrame({'country_sum_mbd':sums,'published_region_mbd':published})
        d['country_minus_region_mbd']=d.country_sum_mbd-d.published_region_mbd
        d['region_id']=region
        regional.append(d.reset_index())
    regional=pd.concat(regional,ignore_index=True)
    regional.to_csv(out/'quality_regional_reconciliation.csv',index=False)
    totals=regional.groupby('period').published_region_mbd.sum(min_count=1)
    attribution=after[['period','country_sum_minus_world_mbd']].copy().set_index('period')
    attribution['regional_sum_minus_world_mbd']=totals-obs[obs.entity_type.eq('world')].set_index('period').production_mbd
    attribution['north_america_country_minus_region_mbd']=regional[regional.region_id.eq('NOAM')].set_index('period').country_minus_region_mbd
    attribution['other_regions_net_mbd']=regional[~regional.region_id.eq('NOAM')].groupby('period').country_minus_region_mbd.sum()
    attribution['unallocated_numeric_residual_mbd']=attribution.country_sum_minus_world_mbd-attribution.regional_sum_minus_world_mbd-attribution.north_america_country_minus_region_mbd-attribution.other_regions_net_mbd
    attribution.reset_index().to_csv(out/'quality_world_attribution.csv',index=False)

    missing=panel[panel.production_mbd.isna()].copy()
    missing['source_presence']=missing.raw_path.fillna('').ne('').map({True:'supplied_null',False:'absent_source_month'})
    missing['lifetime_interpretation']='unresolved_missing_observation'
    missing.loc[missing.status.eq('outside_entity_lifetime'),'lifetime_interpretation']='outside_EIA_statistical_geography_coverage'
    for e in inventory.to_dict('records'):
        boundary=e.get('legal_boundary_month')
        dissolution=e.get('legal_dissolution_month')
        if isinstance(boundary,str):
            mask=missing.country_id.eq(e['stable_id']) & missing.status.eq('outside_entity_lifetime')
            missing.loc[mask & missing.period.lt(boundary),'lifetime_interpretation']='before_legal_boundary_or_predecessor_geography'
            missing.loc[mask & missing.period.ge(boundary),'lifetime_interpretation']='legal_entity_exists_but_EIA_statistical_coverage_not_started'
        if isinstance(dissolution,str):
            mask=missing.country_id.eq(e['stable_id']) & missing.status.eq('outside_entity_lifetime')
            missing.loc[mask & missing.period.gt(dissolution),'lifetime_interpretation']='after_legal_dissolution'
            missing.loc[mask & missing.period.le(dissolution),'lifetime_interpretation']='EIA_successor_statistics_begin_before_legal_dissolution'
    missing[['country_id','period','status','source_presence','lifetime_interpretation','source_data_flag_id','raw_path']].to_csv(out/'quality_missing_observations.csv',index=False)
    missing.groupby(['country_id','country_name','status'],dropna=False).agg(months=('period','size'),start=('period','min'),end=('period','max')).reset_index().to_csv(out/'quality_missingness_summary.csv',index=False)
    # Contiguous ranges distinguish isolated gaps from long absent histories.
    ranges=[]
    for (id,status),part in missing.groupby(['country_id','status']):
        periods=sorted(pd.Period(x,freq='M') for x in part.period)
        first=last=periods[0]; count=1
        for month in periods[1:]:
            if month.ordinal==last.ordinal+1: last=month;count+=1
            else:
                ranges.append({'country_id':id,'status':status,'start':str(first),'end':str(last),'months':count})
                first=last=month;count=1
        ranges.append({'country_id':id,'status':status,'start':str(first),'end':str(last),'months':count})
    pd.DataFrame(ranges).to_csv(out/'quality_missingness_ranges.csv',index=False)

    flags=artifacts['global_production_changes_flagged'].copy()
    flags['absolute_change_mbd']=flags.change_mbd.abs()
    flags=flags.sort_values(['absolute_change_mbd','country_id','period'],ascending=[False,True,True])
    flags.insert(0,'magnitude_rank',range(1,len(flags)+1))
    flags['calendar_month']=flags.period.str[-2:]
    next_values=panel.set_index(['country_id','period']).production_mbd
    flags['next_month_mbd']=[next_values.get((r.country_id,str(pd.Period(r.period,freq='M')+1)),float('nan')) for r in flags.itertuples()]
    flags['near_reversal_next_month']=((flags.next_month_mbd-flags.prior_mbd).abs().le(flags.absolute_change_mbd*.2))
    flags['assessment']='retained_source_value; physical cause not individually established'
    evidence=[]
    for row in flags.itertuples():
        label='unresolved physical attribution; no parsing/unit error detected'
        url=''
        if row.country_id in ['SAU','IRQ','ARE','KWT','QAT','BHR'] and row.period=='2026-03':
            label='official EIA corroborates regional March 2026 shut-ins; exact country magnitude remains source estimate'
            url='https://www.eia.gov/pressroom/releases/press586.php'
        elif row.country_id in ['SAU','RUS','ARE','IRQ','KWT','USA'] and row.period in ['2020-04','2020-05','2020-06']:
            label='pandemic and producer supply cuts plausible; retained estimate, no target substituted'
            url='https://www.eia.gov/todayinenergy/detail.php?id=47056'
        elif row.country_id=='SAU' and row.period in ['2019-09','2019-10']:
            label='official EIA corroborates attack/outage and recovery; retain'
            url='https://www.eia.gov/TodayinEnergy/detail.php?id=41413'
        elif row.country_id=='USA' and row.period in ['2021-02','2021-03']:
            label='winter freeze/offline production and recovery plausible; raw units consistent; retain'
            url='https://www.eia.gov/todayinEnergy/detail.php?id=47896'
        elif row.country_id=='IRQ' and row.period in ['2001-06','2001-07']:
            label='UN documents pumping/export suspension; supports disruption context, not exact production quantity'
            url='https://www.un.org/depts/oip/background/latest/wu010605.html'
        elif row.country_id=='IRQ' and row.period in ['2000-12','2002-04']:
            label='official suspension chronology supports disruption context; exports are not used as production quantities'
            url='https://www.govinfo.gov/content/pkg/CHRG-108shrg95026/pdf/CHRG-108shrg95026.pdf'
        elif row.country_id=='IRQ' and row.period in ['2003-03','2003-04']:
            label='official IEA historical report corroborates war production collapse; exact EIA vintage retained'
            url='https://iea.blob.core.windows.net/assets/c8c659da-ec0f-43ae-b4ef-a9105ad238d6/OMR_2003.pdf'
        elif row.country_id=='ARE' and row.period=='2026-06':
            label='EIA August historical estimated shut-ins show UAE June restart; differing crude-only definition does not validate exact condensate-inclusive magnitude'
            url='https://www.eia.gov/outlooks/steo/archives/aug26.pdf'
        elif row.country_id=='LBY' and row.period.startswith('2011-'):
            label='official EIA documents civil-war production disruptions; retain source estimate'
            url='https://www.eia.gov/international/content/analysis/countries_long/Libya/'
        elif row.country_id=='USA' and row.period in ['2005-09','2008-09']:
            label='official EIA corroborates hurricane shut-ins; retain'
            url='https://www.eia.gov/todayinEnergy/detail.php?id=22712'
        elif row.country_id=='VEN' and row.period in ['2002-12','2003-01']:
            label='official EIA documents strike-related production disruption; retain'
            url='https://www.eia.gov/todayinenergy/detail.php?id=730'
        evidence.append((label,url))
    flags['assessment']=[x[0] for x in evidence];flags['official_context_url']=[x[1] for x in evidence]
    flags.to_csv(out/'quality_changes_ranked.csv',index=False)
    flags.groupby(['country_id','country_name']).agg(flags=('period','size'),largest_absolute_change_mbd=('absolute_change_mbd','max'),jan_flags=('calendar_month',lambda x:int(x.eq('01').sum())),near_reversals=('near_reversal_next_month','sum')).reset_index().sort_values('largest_absolute_change_mbd',ascending=False).to_csv(out/'quality_changes_by_country.csv',index=False)
    flags.groupby('calendar_month').size().rename('flags').to_csv(out/'quality_changes_by_calendar_month.csv')

    geography=[]
    for e in inventory.to_dict('records'):
        part=obs[obs.eia_entity_id.eq(e['eia_entity_id'])]
        row=dict(e,source_rows=len(part),numeric_rows=int(part.production_mbd.notna().sum()),
                 source_start=part.period.min() if len(part) else '',source_end=part.period.max() if len(part) else '',
                 source_geography_types=';'.join(sorted(set(part.source_geography_type))),
                 source_data_flags=';'.join(sorted(set(part.source_data_flag_description)-{''})))
        geography.append(row)
    pd.DataFrame(geography).to_csv(out/'quality_geography_audit.csv',index=False)
    obs.groupby(['eia_entity_id','source_data_flag_id','source_data_flag_description'],dropna=False).agg(rows=('period','size'),start=('period','min'),end=('period','max')).reset_index().to_csv(out/'quality_source_flags.csv',index=False)
    comparisons=artifacts['global_us_canada_comparison']
    comparisons.groupby(['comparison_file','comparison_definition']).agg(months=('period','size'),min_difference_mbd=('difference_mbd','min'),max_difference_mbd=('difference_mbd','max'),mean_difference_mbd=('difference_mbd','mean')).reset_index().to_csv(out/'quality_comparison_summary.csv',index=False)
    # Saved domestic API diagnostic is evidence-only and never a replacement series.
    api=out/'quality_us_api_comparison_source.csv'
    api_check=None
    if api.exists():
        a=pd.read_csv(api);x=pd.read_csv(out/'eia_us.csv')
        joined=a.merge(x[['period','value']],on='period')
        api_check={'overlap_months':len(joined),'max_abs_difference_tbpd':float((joined.value_tbpd-joined.value).abs().max())}
    largest=after.loc[after.country_sum_minus_world_mbd.abs().idxmax()]
    summary={'reviewed_raw_rows':len(records),'raw_pages':run['page_count'],
        'panel_entities':panel.country_id.nunique(),'current_iso_entities':panel.loc[~panel.country_id.str.startswith('EIA:'),'country_id'].nunique(),
        'nonmissing':int(panel.production_mbd.notna().sum()),'missing':int(panel.production_mbd.isna().sum()),
        'missing_status_counts':missing.status.value_counts().to_dict(),'change_flags':len(flags),
        'material_world_months_before':int(before.country_sum_minus_world_mbd.abs().gt(.02).sum()),
        'material_world_months_after':int(after.country_sum_minus_world_mbd.abs().gt(.02).sum()),
        'largest_world_residual_month':largest.period,'largest_world_residual_mbd':float(largest.country_sum_minus_world_mbd),
        'max_numeric_unallocated_residual_mbd':float(attribution.unallocated_numeric_residual_mbd.abs().max()),
        'max_other_region_residual_mbd':float(regional.loc[~regional.region_id.eq('NOAM'),'country_minus_region_mbd'].abs().max()),
        'US_API_matches_saved_XLS':api_check,'historical_as_of_archive':False,
        'root_cause_of_North_America_inconsistency':'not established; country versus published aggregate vintage/definition inconsistency, not collector arithmetic',
        'classification_config_sha256':hashlib.sha256((ROOT/'config/eia_global.yaml').read_bytes()).hexdigest(),
        'regions_config_sha256':hashlib.sha256((ROOT/'config/quality_regions.yaml').read_bytes()).hexdigest(),
        'run_manifest':run.get('run_manifest',''),'readiness':'exploratory country-level research with explicit caveats; aggregate closure and as-of backtesting not validated'}
    protected=ROOT/'logs/quality_baseline/protected_hashes.json'
    if protected.exists():
        saved=json.loads(protected.read_text())
        # Support path/hash map baseline; never display contents of protected files.
        if isinstance(saved,dict):
            original_run=run.get('run_manifest','') in {p.replace('\\','/') for p in saved}
            checked=0
            for path,digest in saved.items():
                # Later live runs legitimately replace cache pointers/latest-response
                # metadata, but must still preserve original payloads/run manifests.
                if not original_run and path.endswith(('.cache.json','.manifest.json')): continue
                if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=digest: raise ValueError('Protected original file changed')
                checked+=1
            summary['protected_original_files_verified']=checked
    (out/'global_quality_summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False),encoding='utf-8')
    return summary

if __name__=='__main__':
    from src.pipeline import global_run
    global_run(offline=True)
