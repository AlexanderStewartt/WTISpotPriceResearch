"""JODI country metadata and selected inventory rows; no flow-rate stock conversion."""
import json
import re

import numpy as np
import pandas as pd

from src.collectors.jodi import ROOT, verify

SOURCE_COLUMNS = ['REF_AREA', 'TIME_PERIOD', 'ENERGY_PRODUCT', 'FLOW_BREAKDOWN',
                  'UNIT_MEASURE', 'OBS_VALUE', 'ASSESSMENT_CODE']
MISSING = {'-': 'not_reported', 'N/A': 'not_applicable', 'x': 'unit_not_applicable',
           '..': 'conversion_factor_unavailable', '': 'blank_source_value'}
BREAKS = {'IN': {'2020-05': 'expanded_PSU_stock_coverage'},
          'NL': {'2007-01': 'reporting_method_change', '2018-01': 'new_collection_system_stock_break'},
          'GB': {'2013-01': 'stock_collection_break'},
          'AU': {'2018-01': 'reporting_method_change_product_scope_unspecified'},
          'AT': {'2012-01': 'potential_stock_break_product_scope_unspecified', '2013-01': 'potential_stock_break_product_scope_unspecified'},
          'HU': {'2004-01': 'pipeline_and_service_station_stocks_excluded', '2013-01': 'stock_break_all_products'},
          'IE': {'2013-01': 'potential_stock_break_product_scope_unspecified'},
          'SI': {'2014-01': 'potential_stock_break_product_scope_unspecified'},
          'SE': {'2014-01': 'potential_stock_break_product_scope_unspecified', '2016-01': 'companies_added_stock_collection'},
          'UA': {'2022-01': 'stock_reporting_method_change'}}
PRODUCT_BREAKS = {('AU', 'GASOLINE', '2017-01'): 'companies_added_stock_collection',
                  ('AU', 'GASDIES', '2017-01'): 'companies_added_stock_collection',
                  ('AT', 'CRUDEOIL', '2016-01'): 'NGL_included_in_crude_definition',
                  ('FI', 'GASOLINE', '2013-01'): 'potential_military_government_reclassification_product_scope_unspecified',
                  ('FI', 'GASDIES', '2013-01'): 'potential_military_government_reclassification_product_scope_unspecified',
                  ('IE', 'GASDIES', '2017-01'): 'stock_reporting_method_change',
                  ('SE', 'GASOLINE', '2015-01'): 'stock_reporting_method_change',
                  ('SE', 'GASDIES', '2015-01'): 'stock_reporting_method_change'}


def methodology_flag(country, product, period):
    return PRODUCT_BREAKS.get((country, product, period), BREAKS.get(country, {}).get(period, ''))


def configuration():
    return json.loads((ROOT / 'config/jodi_sources.json').read_text(encoding='utf-8'))


def metadata(m):
    x = pd.ExcelFile(verify(m))
    names = pd.read_excel(x, sheet_name='Country names', dtype=str).fillna('')
    mapping = {}
    for row in names.to_dict('records'):
        code = row['NewName'].strip()
        name = row['Name'].strip()
        if re.fullmatch('[A-Z]{2}', code) and name:
            if code in mapping and mapping[code].casefold() != name.casefold():
                raise ValueError('Ambiguous official country name: ' + code)
            mapping.setdefault(code, name)
    notes = []
    for sheet in x.sheet_names:
        if sheet == 'Country names': continue
        data = pd.read_excel(x, sheet_name=sheet, dtype=str).fillna('')
        if not {'COUNTRY', 'NOTE TYPE', 'NOTE'}.issubset(data.columns):
            raise ValueError('Unexpected country-note schema')
        for index, row in data.iterrows():
            code = row['COUNTRY'].strip()
            if not code: continue
            notes.append(dict(country_id=code, country_name=mapping.get(code, ''),
                              note_id=f'{sheet}:{index + 2}', organization=sheet,
                              note_type=row['NOTE TYPE'], note=row['NOTE'],
                              raw_file=m['raw_file'], raw_sha256=m['sha256'],
                              retrieved_at=m['retrieved_at']))
    x.close()
    # Newer annual files include Serbia, absent from the 2023 JODI name workbook.
    # JODI codes follow ISO alpha-2; Serbia's name/country status is corroborated by UN M49.
    mapping.update(configuration().get('verified_name_supplements', {}))
    return mapping, pd.DataFrame(notes)


def read_selected(m, products):
    path = verify(m)
    header = pd.read_csv(path, nrows=0).columns.tolist()
    if header != SOURCE_COLUMNS:
        raise ValueError('Unexpected JODI CSV header: ' + str(header))
    parts = []
    scanned = 0
    for chunk in pd.read_csv(path, dtype=str, keep_default_na=False, chunksize=100000):
        scanned += len(chunk)
        selected = chunk[chunk.ENERGY_PRODUCT.isin(products) & chunk.FLOW_BREAKDOWN.isin(['CLOSTLV', 'STOCKCH'])].copy()
        selected['raw_row_number'] = selected.index + 2
        parts.append(selected)
    df = pd.concat(parts, ignore_index=True)
    if df.empty: raise ValueError('No selected inventory rows in annual file')
    if not df.TIME_PERIOD.str.fullmatch(r'\d{4}-(?:0[1-9]|1[0-2])').all():
        raise ValueError('Invalid observation month')
    filename = m['url'].rsplit('/', 1)[-1]
    year = re.search(r'(\d{4})\.csv$', filename)
    if not year or not df.TIME_PERIOD.str.startswith(year.group(1) + '-').all():
        raise ValueError('Annual file and observation-year mismatch')
    if df.duplicated(SOURCE_COLUMNS[:5]).any():
        raise ValueError('Duplicate JODI country-month-product-flow-unit')
    if not df.UNIT_MEASURE.isin(['KBBL', 'KBD', 'KL', 'KTONS', 'CONVBBL']).all():
        raise ValueError('Unrecognized source units')
    if not df.ASSESSMENT_CODE.isin(configuration()['assessment_codes']).all():
        raise ValueError('Unrecognized assessment code')
    df['original_value'] = df.OBS_VALUE
    df['original_units'] = df.UNIT_MEASURE
    df['numeric_value'] = pd.to_numeric(df.OBS_VALUE, errors='coerce')
    if (df.numeric_value.isna() & ~df.OBS_VALUE.isin(MISSING)).any():
        raise ValueError('Unexpected numeric/missing token')
    if np.isinf(df.numeric_value).any(): raise ValueError('Infinite inventory value')
    # Numeric negative stocks are material source anomalies: preserve and flag, not delete.
    df['missingness_flag'] = df.OBS_VALUE.map(MISSING).fillna('')
    df['raw_file'] = m['raw_file']
    df['raw_sha256'] = m['sha256']
    df['retrieved_at'] = m['retrieved_at']
    df['source_url'] = m['url']
    df['source_file_http_last_modified'] = m.get('http_last_modified', '')
    return df, dict(raw_file=m['raw_file'], url=m['url'], rows_scanned=scanned,
                    selected_rows=len(df), months=df.TIME_PERIOD.nunique(),
                    first=df.TIME_PERIOD.min(), last=df.TIME_PERIOD.max(),
                    sha256=m['sha256'], bytes=m['bytes'])


def country_stocks(units, names, note_ids, snapshot):
    df = units[units.FLOW_BREAKDOWN.eq('CLOSTLV') & units.UNIT_MEASURE.eq('KBBL')].copy()
    df = df.rename(columns={'REF_AREA': 'country_id', 'TIME_PERIOD': 'observation_month',
                            'ENERGY_PRODUCT': 'product_code', 'ASSESSMENT_CODE': 'source_assessment_code'})
    cfg = configuration()
    df['source'] = 'JODI-Oil'
    df['geography_id'] = df.country_id
    df['country_name'] = df.country_id.map(names)
    df['geography_type'] = 'country_or_economy'
    df['series_id'] = 'JODI-OIL.' + df.country_id + '.' + df.product_code + '.CLOSTLV.KBBL.M'
    df['frequency'] = 'monthly'
    df['product_definition'] = df.product_code.map(cfg['products'])
    austria_ngl = df.country_id.eq('AT') & df.product_code.eq('CRUDEOIL') & df.observation_month.ge('2016-01')
    df.loc[austria_ngl, 'product_definition'] = 'Crude oil figure includes NGL from January 2016 per Austria country notes'
    df['inventory_definition'] = 'Closing stocks at calendar month end'
    df['stock_scope'] = 'Reported primary stocks; national territory basis intended'
    df.loc[df.country_id.eq('IN'), 'stock_scope'] = df.loc[df.country_id.eq('IN'), 'observation_month'].map(
        lambda p: 'Refinery stocks only; incomplete refinery coverage' if p < '2020-05' else 'Refinery and PSU marketing stocks; incomplete private coverage')
    df['government_stock_coverage'] = 'not individually verified; may be included'
    df.loc[df.country_id.eq('FI') & df.product_code.ne('CRUDEOIL') & df.observation_month.ge('2013-01'), 'government_stock_coverage'] = 'Government-stock classification evidenced by military reclassification; exact product coverage unspecified'
    df['commercial_only'] = 'not established'
    df['inventory_million_barrels'] = df.numeric_value / 1000
    df['conversion_method'] = 'source KBBL divided by 1000; no assumed density'
    df['source_quality_status'] = df.source_assessment_code.map(cfg['assessment_codes'])
    df['methodology_change_flag'] = [methodology_flag(c, product, p) for c, product, p in zip(df.country_id, df.product_code, df.observation_month)]
    df['validation_flag'] = np.where(df.inventory_million_barrels.lt(0), 'negative_closing_stock', '')
    df['definition_caveat'] = ''
    df.loc[df.country_id.eq('RU') & df.product_code.eq('CRUDEOIL'), 'definition_caveat'] = 'Source says unexplained reserves excluded after definition change; effective date unspecified in notes'
    df.loc[austria_ngl, 'definition_caveat'] = 'Austria crude includes NGL; not the same product definition as NGL-excluding crude histories'
    df.loc[df.country_id.eq('HU') & df.observation_month.ge('2004-01'), 'stock_scope'] = 'Reported stocks exclude holdings in pipelines and at service stations'
    df['country_note_refs'] = df.country_id.map(note_ids).fillna('')
    df['dataset_snapshot_id'] = snapshot
    df['vintage_id'] = snapshot
    df['source_dataset_version'] = ''
    df['source_dataset_update_date'] = ''
    df['source_update_scope'] = 'unknown; file HTTP Last-Modified retained separately'
    df['release_date'] = ''
    df['release_datetime'] = ''
    df['release_timezone'] = ''
    df['release_precision'] = 'unknown'
    df['availability_limitation'] = 'Current revised history; no original observation-release evidence'
    keep = ['source', 'series_id', 'country_id', 'geography_id', 'country_name', 'geography_type',
            'observation_month', 'frequency', 'product_code', 'product_definition', 'inventory_definition',
            'stock_scope', 'government_stock_coverage', 'commercial_only', 'original_value', 'original_units',
            'inventory_million_barrels', 'conversion_method', 'source_assessment_code', 'source_quality_status',
            'missingness_flag', 'methodology_change_flag', 'validation_flag', 'definition_caveat', 'country_note_refs', 'retrieved_at',
            'dataset_snapshot_id', 'vintage_id', 'source_dataset_version', 'source_dataset_update_date',
            'source_update_scope', 'source_file_http_last_modified', 'release_date', 'release_datetime',
            'release_timezone', 'release_precision', 'availability_limitation', 'raw_file', 'raw_sha256',
            'raw_row_number', 'source_url']
    return df[keep].sort_values(['country_id', 'product_code', 'observation_month']).reset_index(drop=True)


def validate_stocks(df):
    required = ['series_id', 'country_id', 'country_name', 'observation_month', 'product_code',
                'original_units', 'source_assessment_code', 'retrieved_at', 'dataset_snapshot_id',
                'raw_file', 'raw_sha256']
    for col in required:
        if df[col].isna().any() or df[col].eq('').any(): raise ValueError('Missing required ' + col)
    if df.duplicated(['series_id', 'observation_month', 'dataset_snapshot_id']).any():
        raise ValueError('Duplicate processed country-month stock')
    if not df.original_units.eq('KBBL').all(): raise ValueError('Closing stock must not use flow-rate units')
    values = pd.to_numeric(df.original_value, errors='coerce') / 1000
    if not np.allclose(values, df.inventory_million_barrels, equal_nan=True, rtol=0, atol=1e-10):
        raise ValueError('Incorrect stock unit conversion')
    if (df.inventory_million_barrels.isna() & df.missingness_flag.eq('')).any():
        raise ValueError('Missing value without source flag')
    if (pd.to_datetime(df.observation_month + '-01') > pd.to_datetime(df.retrieved_at, utc=True).dt.tz_localize(None)).any():
        raise ValueError('Observation month after retrieval')
    if not df.country_id.str.fullmatch('[A-Z]{2}').all(): raise ValueError('Non-economy identifier')
    return dict(rows=len(df), numeric_rows=int(df.inventory_million_barrels.notna().sum()),
                source_missing_rows=int(df.inventory_million_barrels.isna().sum()),
                countries_in_file=int(df.country_id.nunique()),
                countries_with_numeric_stocks=int(df.loc[df.inventory_million_barrels.notna(), 'country_id'].nunique()),
                first_month=df.observation_month.min(), last_month=df.observation_month.max(), errors=[])


def inventory_changes(df):
    parts = []
    for _, g in df.groupby('series_id', sort=False):
        g = g.sort_values('observation_month').copy()
        month = pd.PeriodIndex(g.observation_month, freq='M').asi8
        adjacent = pd.Series(month, index=g.index).diff().eq(1)
        valid = adjacent & g.inventory_million_barrels.notna() & g.inventory_million_barrels.shift().notna()
        invalid_level = g.inventory_million_barrels.lt(0) | g.inventory_million_barrels.shift().lt(0)
        break_flag = g.methodology_change_flag.ne('')
        g['previous_observation_month'] = g.observation_month.shift()
        g['previous_inventory_million_barrels'] = g.inventory_million_barrels.shift()
        g['consecutive_change_million_barrels'] = g.inventory_million_barrels.diff().where(valid & ~break_flag & ~invalid_level)
        g['change_flag'] = np.select([break_flag, ~adjacent, ~valid, invalid_level],
                                     ['documented_methodology_break', 'first_or_missing_month', 'missing_source_level', 'negative_source_stock_level'], default='')
        g['previous_assessment_code'] = g.source_assessment_code.shift()
        parts.append(g)
    return pd.concat(parts, ignore_index=True)
