"""Separate international commands: python -m src.jodi_pipeline assess|pilot|collect|rebuild."""
import argparse
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from src.collectors.jodi import ROOT, RAW, DOWNLOADS, fetch, manifests, verify, page_links
from src.cleaning.jodi import configuration, metadata, read_selected, country_stocks, validate_stocks, inventory_changes

OUT = ROOT / 'data/processed/international'
DOCS = ['https://www.jodidata.org/oil/support/definitions.aspx',
        'https://www.jodidata.org/oil/support/user-guide/assessments.aspx',
        'https://www.jodidata.org/oil/participants/participating-economies.aspx',
        'https://www.jodidata.org/oil/participants/participation-assessment.aspx',
        'https://www.jodidata.org/oil/support/update-calendar.aspx',
        'https://www.jodidata.org/_resources/files/downloads/manuals/jodi-oil-2nd-manual.pdf']


def assess(refresh=False):
    index = fetch(DOWNLOADS, 'downloads_index', refresh)
    links = page_links(index)
    for url in DOCS: fetch(url, 'documentation', refresh)
    metadata_files = {}
    for token, kind in [('country-note', 'country_notes'), ('availability_by_country', 'availability'), ('item-names', 'item_codes')]:
        matches = [url for url in links if token in url]
        if len(matches) != 1: raise ValueError('Metadata link missing or ambiguous: ' + kind)
        metadata_files[kind] = fetch(matches[0], kind, refresh)
    participation = next(m for m in reversed(manifests()) if m['url'].endswith('/participation-assessment.aspx'))
    reports = [url for url in page_links(participation) if 'participation-assessment' in url and url.endswith('.pdf')]
    if reports: fetch(reports[0], 'participation_report', refresh)
    names, notes = metadata(metadata_files['country_notes'])
    OUT.mkdir(parents=True, exist_ok=True)
    notes.to_csv(OUT / 'country_notes.csv', index=False)
    pd.DataFrame([dict(country_id=k, country_name=v) for k, v in sorted(names.items())]).to_csv(OUT / 'economy_identifiers.csv', index=False)
    availability = pd.read_excel(verify(metadata_files['availability']), dtype=str).fillna('')
    availability.to_csv(OUT / 'source_submission_availability.csv', index=False)
    annual = [u for u in links if re.search(r'/annual-csv/(?:primary|secondary)/[^/]*\d{4}\.csv$', u)]
    if not annual: raise ValueError('No official annual download links')
    print(f'Assessment preserved: {len(names)} official economy IDs, {len(notes)} country notes, {len(annual)} annual links.')
    return index, metadata_files


def save_run(index, metadata_files, files, kind):
    run = dict(kind=kind, created_at=datetime.now(timezone.utc).isoformat(), index=index,
               metadata=metadata_files, files=files,
               expected_urls=[m['url'] for m in files],
               historical_availability='Current revised annual histories; first-release vintages unavailable')
    identity = json.dumps([(m['url'], m['sha256'], m['retrieved_at']) for m in files], sort_keys=True)
    run['dataset_snapshot_id'] = 'JODI:' + hashlib.sha256(identity.encode()).hexdigest()[:24]
    path = RAW / 'runs' / (run['created_at'].replace(':', '').replace('+', '_') + '_' + kind + '.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(run, indent=2), encoding='utf-8')
    return path


def pilot(refresh=False, assessment=None):
    index, meta = assessment or assess(refresh)
    cfg = configuration()
    links = page_links(index)
    year = str(cfg['pilot_year'])
    matches = [u for u in links if '/primary/' in u and u.endswith('/' + year + '.csv')]
    if len(matches) != 1: raise ValueError('Official crude pilot link missing')
    file = fetch(matches[0], 'annual_primary', refresh)
    names, notes = metadata(meta['country_notes'])
    units, audit = read_selected(file, ['CRUDEOIL'])
    selected = units[units.REF_AREA.isin(cfg['pilot_countries'])]
    stocks = country_stocks(selected, names, {}, 'pilot:' + file['sha256'][:16])
    result = validate_stocks(stocks)
    if not {'JP', 'KR', 'CA', 'IN', 'US'}.issubset(set(stocks.loc[stocks.inventory_million_barrels.notna(), 'country_id'])):
        raise ValueError('Pilot lacks expected numeric reporting countries')
    if not stocks[stocks.country_id.eq('CN')].inventory_million_barrels.isna().all():
        raise ValueError('China pilot now has stock levels: review country notes before expanding')
    result.update(stage='live_crude_pilot', countries=cfg['pilot_countries'], file_audit=audit)
    OUT.mkdir(parents=True, exist_ok=True)
    stocks.to_csv(OUT / 'pilot_crude_monthly.csv', index=False)
    (OUT / 'pilot_validation.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(f"LIVE crude pilot passed: {len(stocks)} rows; {result['numeric_rows']} numeric; source missingness preserved.")
    save_run(index, meta, [file], 'pilot')
    return index, meta


def collect(refresh=False):
    assessment = assess(refresh)
    pilot(False, assessment)
    index, meta = assessment
    urls = [u for u in page_links(index) if re.search(r'/annual-csv/(?:primary|secondary)/[^/]*\d{4}\.csv$', u)]
    urls = sorted(u for u in urls if int(re.search(r'(\d{4})\.csv$', u).group(1)) >= configuration()['start_year'])
    # A small bounded pool downloads each official annual file once, not per country/series.
    def download(url):
        m = fetch(url, 'annual_primary' if '/primary/' in url else 'annual_secondary', refresh)
        print('Preserved ' + url.rsplit('/annual-csv/', 1)[-1], flush=True)
        return m
    # Manifest append is serialized within the collector.
    with ThreadPoolExecutor(max_workers=3) as pool:
        files = list(pool.map(download, urls))
    by_family = {family: {int(re.search(r'(\d{4})\.csv$', m['url']).group(1)) for m in files if f'/{family}/' in m['url']} for family in ['primary', 'secondary']}
    for family, years in by_family.items():
        if years != set(range(min(years), max(years) + 1)):
            raise ValueError('Missing annual file in ' + family)
    if by_family['primary'] != by_family['secondary']: raise ValueError('Primary/secondary annual coverage differs')
    run_path = save_run(index, meta, files, 'full')
    return rebuild(run_path)


def coverage_table(stocks):
    rows = []
    gaps = []
    for (country, product), g in stocks.groupby(['country_id', 'product_code']):
        numeric = g[g.inventory_million_barrels.notna()].sort_values('observation_month')
        window = pd.period_range(stocks.observation_month.min(), stocks.observation_month.max(), freq='M').astype(str)
        observed = set(g.observation_month)
        absent = [p for p in window if p not in observed]
        for p in absent: gaps.append(dict(country_id=country, product_code=product, observation_month=p, missingness_flag='absent_source_row'))
        inside = 0
        longest = 0
        current = 0
        if len(numeric):
            interior = pd.period_range(numeric.observation_month.min(), numeric.observation_month.max(), freq='M').astype(str)
            usable = set(numeric.observation_month)
            inside = sum(p not in usable for p in interior)
            for period in interior:
                current = current + 1 if period in usable else 0
                longest = max(longest, current)
        last_month = pd.Period(numeric.observation_month.max(), freq='M') if len(numeric) else None
        dataset_last = pd.Period(stocks.observation_month.max(), freq='M')
        retrieval_month = pd.Period(pd.to_datetime(g.retrieved_at, utc=True).max().strftime('%Y-%m'), freq='M')
        rows.append(dict(country_id=country, country_name=g.country_name.iloc[0], product_code=product,
                         first_numeric_month=numeric.observation_month.min() if len(numeric) else '',
                         last_numeric_month=numeric.observation_month.max() if len(numeric) else '',
                         source_rows=len(g), numeric_observations=len(numeric), source_missing_rows=len(g)-len(numeric),
                         absent_source_months=len(absent), dataset_window_months=len(window),
                         missing_share_dataset_window=(len(window)-len(numeric))/len(window),
                         missing_inside_numeric_span=inside, longest_consecutive_numeric_months=longest,
                         trailing_months_without_numeric_in_dataset_window=dataset_last.ordinal-last_month.ordinal if last_month else len(window),
                         months_from_last_numeric_to_retrieval_month=retrieval_month.ordinal-last_month.ordinal if last_month else '',
                         assessment_1_numeric=int(numeric.source_assessment_code.eq('1').sum()),
                         assessment_2_numeric=int(numeric.source_assessment_code.eq('2').sum()),
                         assessment_3_numeric=int(numeric.source_assessment_code.eq('3').sum()),
                         assessment_4_numeric=int(numeric.source_assessment_code.eq('4').sum()),
                         zero_numeric_observations=int(numeric.inventory_million_barrels.eq(0).sum()),
                         positive_numeric_observations=int(numeric.inventory_million_barrels.gt(0).sum()),
                         negative_numeric_observations=int(numeric.inventory_million_barrels.lt(0).sum()),
                         government_stock_coverage=g.government_stock_coverage.iloc[0]))
    return pd.DataFrame(rows), pd.DataFrame(gaps, columns=['country_id', 'product_code', 'observation_month', 'missingness_flag'])


def quality_flags(stocks, derived):
    keys = ['series_id', 'country_id', 'country_name', 'observation_month', 'product_code', 'raw_file', 'raw_sha256']
    flags = []
    checks = [(stocks.inventory_million_barrels.isna(), 'source_value_missing'),
              (stocks.source_assessment_code.ne('1') & stocks.inventory_million_barrels.notna(), 'source_assessment_requires_review'),
              (stocks.inventory_million_barrels.lt(0), 'negative_closing_stock'),
              (stocks.inventory_million_barrels.eq(0), 'zero_closing_stock_review'),
              (stocks.inventory_million_barrels.gt(2000), 'stock_above_2000_million_barrels'),
              (stocks.methodology_change_flag.ne(''), 'documented_methodology_break')]
    for mask, issue in checks:
        f = stocks.loc[mask, keys].copy(); f['issue'] = issue; flags.append(f)
    material = derived.consecutive_change_million_barrels.abs().gt(10) & (
        derived.consecutive_change_million_barrels.abs() / derived.previous_inventory_million_barrels.abs().replace(0, np.nan)).gt(.25)
    f = derived.loc[material, keys].copy(); f['issue'] = 'large_change_over_10_million_and_25_percent'; flags.append(f)
    return pd.concat(flags, ignore_index=True)


def unit_checks(units):
    closing = units[units.FLOW_BREAKDOWN.eq('CLOSTLV')]
    keys = ['REF_AREA', 'TIME_PERIOD', 'ENERGY_PRODUCT']
    pivot = closing.pivot(index=keys, columns='UNIT_MEASURE', values='numeric_value')
    issues = []
    for unit, factor in [('KL', 6.289810770432105)]:
        if unit not in pivot or 'KBBL' not in pivot: continue
        difference = (pivot[unit] * factor - pivot.KBBL) / 1000
        mask = difference.abs().gt(1) & (difference.abs() / (pivot.KBBL / 1000).abs().replace(0, np.nan)).gt(.05)
        a = pivot.loc[mask, [unit, 'KBBL']].reset_index(); a['issue'] = 'volume_conversion_diff_over_1_million_and_5_percent'
        a['difference_million_barrels'] = difference[mask].values; issues.append(a)
    return pd.concat(issues, ignore_index=True) if issues else pd.DataFrame(columns=keys+['KL','KBBL','issue','difference_million_barrels'])


def rebuild(run_path=None):
    if run_path is None:
        paths = sorted((RAW / 'runs').glob('*_full.json'))
        if not paths: raise ValueError('No complete international collection; run collect first')
        run_path = paths[-1]
    run = json.loads(Path(run_path).read_text(encoding='utf-8'))
    if run['kind'] != 'full': raise ValueError('A pilot is not a complete international collection')
    for m in manifests(): verify(m)
    if set(run['expected_urls']) != {m['url'] for m in run['files']} or len(run['expected_urls']) != len(run['files']):
        raise ValueError('Collection manifest completeness mismatch')
    for m in [run['index'], *run['metadata'].values(), *run['files']]: verify(m)
    official_expected = {u for u in page_links(run['index']) if re.search(r'/annual-csv/(?:primary|secondary)/[^/]*\d{4}\.csv$', u)
                         and int(re.search(r'(\d{4})\.csv$', u).group(1)) >= configuration()['start_year']}
    if official_expected != set(run['expected_urls']):
        raise ValueError('Missing official annual download from collection run')
    names, notes = metadata(run['metadata']['country_notes'])
    note_refs = notes.groupby('country_id').note_id.agg(';'.join).to_dict()
    units = []; audits = []
    for m in run['files']:
        selected, audit = read_selected(m, ['CRUDEOIL'] if '/primary/' in m['url'] else ['GASOLINE', 'GASDIES'])
        units.append(selected); audits.append(audit)
    units = pd.concat(units, ignore_index=True)
    if units.duplicated(['REF_AREA','TIME_PERIOD','ENERGY_PRODUCT','FLOW_BREAKDOWN','UNIT_MEASURE']).any():
        raise ValueError('Overlapping annual downloads create duplicate observations')
    unknown = units[~units.REF_AREA.isin(names)].copy()
    OUT.mkdir(parents=True, exist_ok=True)
    unknown.to_csv(OUT / 'unclassified_geographies.csv', index=False)
    if not unknown.empty:
        raise ValueError('Unclassified economies/aggregates need metadata review: ' + ','.join(unknown.REF_AREA.unique()))
    units['dataset_snapshot_id'] = run['dataset_snapshot_id']
    stocks = country_stocks(units, names, note_refs, run['dataset_snapshot_id'])
    result = validate_stocks(stocks)
    derived = inventory_changes(stocks)
    reported = units[units.FLOW_BREAKDOWN.eq('STOCKCH') & units.UNIT_MEASURE.eq('KBBL')][
        ['REF_AREA','TIME_PERIOD','ENERGY_PRODUCT','numeric_value','OBS_VALUE','ASSESSMENT_CODE','raw_file','raw_sha256']].rename(
        columns={'REF_AREA':'country_id','TIME_PERIOD':'observation_month','ENERGY_PRODUCT':'product_code',
                 'OBS_VALUE':'reported_change_original_value','ASSESSMENT_CODE':'reported_change_assessment_code',
                 'raw_file':'reported_change_raw_file','raw_sha256':'reported_change_raw_sha256'})
    reported['reported_change_million_barrels'] = reported.pop('numeric_value') / 1000
    derived = derived.merge(reported, on=['country_id','observation_month','product_code'], how='left', validate='one_to_one')
    derived['derived_minus_reported_change_million_barrels'] = derived.consecutive_change_million_barrels - derived.reported_change_million_barrels
    derived['reported_change_check_flag'] = np.where(derived.derived_minus_reported_change_million_barrels.abs().gt(1), 'difference_over_1_million_barrels_review', '')
    coverage, gaps = coverage_table(stocks)
    flags = quality_flags(stocks, derived)
    conversion_flags = unit_checks(units)
    OUT.mkdir(parents=True, exist_ok=True)
    stocks.to_csv(OUT / 'inventory_monthly.csv', index=False)
    stocks[stocks.country_id.eq('US')].to_csv(OUT / 'jodi_us_monthly_comparison.csv', index=False)
    units.to_csv(OUT / 'source_inventory_units.csv', index=False)
    derived.to_csv(OUT / 'changes_monthly.csv', index=False)
    coverage.to_csv(OUT / 'coverage.csv', index=False)
    coverage[coverage.country_id.isin(configuration()['priority_countries'])].to_csv(OUT / 'priority_coverage.csv', index=False)
    coverage[coverage.country_id.ne('US') & coverage.positive_numeric_observations.ge(120)].sort_values(['product_code','numeric_observations'], ascending=[True,False]).to_csv(OUT / 'long_history_candidates.csv', index=False)
    gaps.to_csv(OUT / 'absent_source_months.csv', index=False)
    flags.to_csv(OUT / 'quality_flags.csv', index=False)
    conversion_flags.to_csv(OUT / 'unit_comparison_flags.csv', index=False)
    notes.to_csv(OUT / 'country_notes.csv', index=False)
    stocks.loc[stocks.methodology_change_flag.ne(''), ['country_id','country_name','product_code','observation_month',
                'methodology_change_flag','country_note_refs','raw_file','raw_sha256']].to_csv(OUT / 'methodology_events.csv', index=False)
    pd.DataFrame(audits).to_csv(OUT / 'annual_file_audit.csv', index=False)
    latest_year = max(int(a['last'][:4]) for a in audits)
    if any(a['months'] != 12 for a in audits if int(a['first'][:4]) < latest_year):
        raise ValueError('Historical annual file does not contain all twelve calendar months')
    result.update(dataset_snapshot_id=run['dataset_snapshot_id'], run_manifest=str(Path(run_path).relative_to(ROOT)),
                  annual_files=len(audits), full_source_rows_scanned=sum(a['rows_scanned'] for a in audits),
                  selected_source_unit_rows=len(units), quality_flag_counts=flags.issue.value_counts().to_dict(),
                  volume_conversion_flags=len(conversion_flags), absent_source_months=len(gaps),
                  reported_change_difference_flags=int(derived.reported_change_check_flag.ne('').sum()),
                  release_dates_recovered=0, published_dataset_versions_recovered=0,
                  original_first_release_vintages_recovered=0, raw_files_verified=len(manifests()))
    result['numeric_negative_source_levels'] = int(stocks.inventory_million_barrels.lt(0).sum())
    result['countries_with_positive_stocks'] = int(stocks.loc[stocks.inventory_million_barrels.gt(0), 'country_id'].nunique())
    result['source_token_counts'] = stocks.loc[stocks.inventory_million_barrels.isna(), 'original_value'].value_counts().to_dict()
    (OUT / 'validation_summary.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    # Compact derived snapshots make future local vintage comparisons possible.
    snapshot_dir = OUT / 'snapshots'; snapshot_dir.mkdir(exist_ok=True)
    stocks.to_csv(snapshot_dir / (run['dataset_snapshot_id'].replace(':','_') + '.csv.gz'), index=False)
    # Metadata identifiers must reflect supplements used by this particular rebuild.
    pd.DataFrame([dict(country_id=k, country_name=v) for k, v in sorted(names.items())]).to_csv(OUT / 'economy_identifiers.csv', index=False)
    from src.analysis.jodi_reporting import report, charts
    report(stocks, coverage, result)
    charts(stocks, derived)
    summary = coverage.groupby('product_code').agg(countries_with_numeric=('numeric_observations',lambda s:int(s.gt(0).sum())), numeric_observations=('numeric_observations','sum'))
    print(summary.to_string())
    print(f"International rebuild passed: {len(stocks)} stock rows; {len(audits)} annual files; EIA outputs untouched.")
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['assess','pilot','collect','rebuild'])
    parser.add_argument('--refresh', action='store_true')
    args = parser.parse_args()
    if args.command == 'assess': assess(args.refresh)
    elif args.command == 'pilot': pilot(args.refresh)
    elif args.command == 'collect': collect(args.refresh)
    else: rebuild()
