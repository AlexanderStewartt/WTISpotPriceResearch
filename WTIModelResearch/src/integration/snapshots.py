"""Read-only source selection, integrity manifests and immutable local snapshots."""
import json
import pandas as pd
from src.common import ROOT, config, sha, timestamp, write_json

def select_rows(key, d, f):
    if key == 'supply':
        return d[d.country_id.isin(f['supply_countries']) & d.product_definition.eq('crude_plus_lease_condensate') & d.entity_type.eq('country')]
    if key == 'inventory_us':
        return d[d.series_id.isin(f['us_stocks']) & d.frequency.eq('weekly')]
    if key == 'inventory_intl':
        return d[d.country_id.isin(f['international_stock_countries']) & d.product_code.eq('CRUDEOIL') & d.original_units.eq('KBBL')]
    if key == 'refinery':
        return d[d.geographic_id.eq('US') & d.frequency.eq('monthly') & d.measurement_id.isin(f['refinery_measurements']) & d.vintage_class.eq('latest_history')]
    if key == 'demand_us':
        return d[d.frequency.eq('M') & d.geography_id.eq('US')]
    if key == 'demand_intl':
        return d[d.geography_id.isin(f['international_demand_countries']) & d.series_id.eq(f['international_demand_series']) & d.original_unit.eq('KBD')]
    raise ValueError(key)

def prepare(offline=False):
    manifest_path = ROOT / 'data/snapshots/manifest.json'
    if manifest_path.exists():
        m = json.loads(manifest_path.read_text(encoding='utf-8'))
        for row in m['files']:
            if sha(ROOT / row['snapshot_file']) != row['snapshot_sha256']:
                raise ValueError('Snapshot checksum mismatch: ' + row['key'])
        return m
    if offline:
        raise FileNotFoundError('Offline snapshots missing; run once without --offline')
    s, f = config('sources'), config('features')
    rows = []
    for key, spec in s['sources'].items():
        path = pd.io.common.stringify_path(s['desktop_root'] + '/' + spec['module'] + '/' + spec['file'])
        before = sha(path)
        d = pd.read_csv(path, low_memory=False)
        selected = select_rows(key, d, f).copy()
        if selected.empty:
            raise ValueError('No selected observations: ' + key)
        out = f'data/snapshots/{key}.csv'
        selected.to_csv(ROOT / out, index=False)
        if sha(path) != before:
            raise ValueError('Source changed during read')
        metadata = {}
        for col in ['retrieved_at','vintage_id','dataset_snapshot_id','report_vintage_id','release_date','publication_date','source_dataset_update_date','source_dataset_version','release_information_scope','availability_limitation']:
            if col in selected:
                vals = selected[col].dropna().astype(str).unique().tolist()
                metadata[col] = vals
        rows.append(dict(key=key, module=spec['module'], source_path=path, source_sha256=before,
                         source_rows=len(d), selected_rows=len(selected), snapshot_file=out,
                         snapshot_sha256=sha(ROOT/out), snapshot_timestamp=timestamp(),
                         selection='config/features.yaml; selected source rows only, all original columns retained', metadata=metadata))
        print(f'Snapshotted {key}: {len(selected)} selected rows', flush=True)
    m = dict(created_at=timestamp(), vintage_type='current revised histories, NOT historical as-of data', files=rows)
    write_json('data/snapshots/manifest.json', m)
    return m
