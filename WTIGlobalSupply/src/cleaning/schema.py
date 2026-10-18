import pandas as pd
from src.collectors.common import ROOT

COLUMNS = ['country_code','country','region_code','region','period','frequency','value','unit','product_definition',
           'observation_type','source','series_id','series_name','publication_date',
           'publication_date_scope','source_release_date','retrieved_at','raw_path','raw_sha256',
           'source_unit','source_value','status','definition_break','transformation']

def record(meta, **values):
    row = {c: '' for c in COLUMNS}
    row.update(frequency='monthly', observation_type='production_estimate',
               retrieved_at=meta['retrieved_at'], raw_path=meta['raw_path'],
               raw_sha256=meta['sha256'], publication_date_scope='not_supplied')
    row.update(values)
    return row

def save(rows, name):
    df = pd.DataFrame(rows, columns=COLUMNS)
    if df.empty:
        raise ValueError('No observations selected')
    df['period'] = pd.to_datetime(df['period']).dt.strftime('%Y-%m')
    df['value'] = pd.to_numeric(df['value'], errors='raise')
    keys = ['source','series_id','country_code','region_code','period']
    if df.duplicated(keys).any():
        raise ValueError('Duplicate observation keys')
    if (df['value'].dropna() < 0).any():
        raise ValueError('Negative production')
    result, coverage = [], []
    for _, group in df.groupby(['source','series_id','country_code','region_code'], sort=False,dropna=False):
        group = group.sort_values('period').copy()
        existing = set(group.period)
        expected = pd.period_range(group.period.min(), group.period.max(), freq='M').astype(str)
        for period in expected:
            if period not in existing:
                row = group.iloc[0].to_dict()
                row.update(period=period, value=None, source_value='', status='missing_period',
                           raw_path='',raw_sha256='',transformation='calendar gap; no interpolation')
                result.append(row)
        missing=group.value.isna()
        group.loc[missing,'status']=group.loc[missing,'status'].apply(lambda s: (s+';' if s else '')+'missing_value')
        result.extend(group.to_dict('records'))
        coverage.append({'source':group.source.iloc[0], 'series_id':group.series_id.iloc[0],
                         'country':group.country.iloc[0], 'start':group.period.min(),
                         'end':group.period.max(), 'observations':len(group),
                         'missing_periods':len(set(expected)-existing),
                         'missing_values':int(group.value.isna().sum()),
                         'product_definition':group.product_definition.iloc[0],
                         'unit':group.unit.iloc[0]})
    out = ROOT / 'data' / 'processed'
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(result, columns=COLUMNS).sort_values(keys).to_csv(out / (name+'.csv'), index=False)
    pd.DataFrame(coverage).to_csv(out / (name+'_coverage.csv'), index=False)
    print(pd.DataFrame(coverage).to_string(index=False))
    return pd.DataFrame(result, columns=COLUMNS)
