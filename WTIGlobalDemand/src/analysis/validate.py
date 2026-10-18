import hashlib
import pandas as pd
import re,numpy as np
from src.collectors.common import ROOT
KEY=['source','series_id','geography_id','period','vintage_id']
def validate(d):
    required=KEY+['frequency','definition','measurement_type','original_unit','raw_file','sha256','retrieved_at']
    for col in required:
        if col not in d or d[col].isna().any(): raise ValueError('Missing required '+col)
    if d.duplicated(KEY).any(): raise ValueError('Duplicate observation keys')
    numeric=pd.to_numeric(d.original_value,errors='raise')
    if not np.isfinite(numeric.dropna()).all(): raise ValueError('Nonfinite source values')
    for r in d[['period','frequency']].itertuples(index=False):
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}' if r.frequency=='W' else r'\d{4}-\d{2}',r.period): raise ValueError('Period convention failure')
        if r.frequency=='W' and pd.Timestamp(r.period).dayofweek!=4: raise ValueError('Expected Friday week end')
    units={'eia':{'thousand_barrels/day'},'jodi':{'KBD','KTONS'},'fhwa':{'million_vehicle_miles'},'bts':{'million_US_gallons'}}
    for source,g in d.groupby('source'):
        if not set(g.original_unit)<=units[source]: raise ValueError('Unexpected original units')
    for r in d[['original_value','original_unit','standardized_value','standardized_unit','period']].itertuples(index=False):
        if pd.isna(r.original_value):
            if pd.notna(r.standardized_value): raise ValueError('Missing source converted to numeric')
            continue
        if r.original_unit in ['thousand_barrels/day','KBD']: expected=r.original_value/1000; unit='million_barrels/day'
        elif r.original_unit=='million_vehicle_miles': expected=r.original_value/1000; unit='billion_vehicle_miles'
        elif r.original_unit=='million_US_gallons': expected=r.original_value/42/pd.Timestamp(r.period).days_in_month; unit='million_barrels/day'
        else:
            if pd.notna(r.standardized_value): raise ValueError('Unsupported mass conversion')
            continue
        if not np.isclose(r.standardized_value,expected,rtol=1e-10,atol=1e-12): raise ValueError('Unit conversion mismatch')
        if r.standardized_unit!=unit: raise ValueError('Standardized unit label mismatch')
    if 'release_date' in d:
        known=d.release_date.fillna('').ne('')
        if (known & d.release_precision.eq('unknown')).any(): raise ValueError('Known release missing precision')
        pd.to_datetime(d.loc[known,'release_date'],format='%Y-%m-%d',errors='raise')
    if d.source.eq('jodi').any():
        if not set(d.loc[d.source.eq('jodi'),'quality_code'].astype(str)) <= {'1','2','3','4'}: raise ValueError('Unknown JODI assessment code')
    for raw,checksum in d[['raw_file','sha256']].drop_duplicates().itertuples(index=False,name=None):
        if hashlib.sha256((ROOT/raw).read_bytes()).hexdigest()!=checksum: raise ValueError('Raw checksum mismatch')
    pd.to_datetime(d['period'],format='mixed',errors='raise')
    if not d.frequency.isin(['W','M']).all(): raise ValueError('Unknown frequency')
    issues=[]
    if d.source.eq('jodi').any() and not d.series_id.str.contains(r'\.TOTDEMO\.').all(): raise ValueError('Non-demand JODI flow in demand table')
    if d.source.eq('jodi').all():
        for (geo,unit),g in d.groupby(['geography_id','original_unit']):
            table=g.pivot(index='period',columns='measurement',values='original_value')
            relationships=[('kerosene_type_jet_fuel','total_kerosenes')]+[(c,'total_oil_products_including_direct_use') for c in ['motor_and_aviation_gasoline','gas_diesel_oil','kerosene_type_jet_fuel','total_kerosenes']]
            for child,parent in relationships:
                if child not in table or parent not in table: continue
                bad=(table[child]>table[parent]*1.01) & table[parent].gt(0)
                for period in table.index[bad]:
                    r=g[g.period.eq(period)&g.measurement.eq(child)].iloc[0]
                    issues.append(dict(series_id=r.series_id,geography_id=geo,period=period,issue='component_exceeds_parent_review',vintage_id=r.vintage_id))
    for key,g in d.groupby(['series_id','geography_id','vintage_id']):
        g=g.sort_values('period'); dates=pd.to_datetime(g.period,format='mixed')
        expected=pd.date_range(dates.min(),dates.max(),freq='W-FRI' if g.frequency.iloc[0]=='W' else 'MS')
        missing=expected.difference(dates)
        for p in missing: issues.append(dict(series_id=key[0],geography_id=key[1],period=str(p.date()),issue='absent_period',vintage_id=key[2]))
        values=pd.to_numeric(g.original_value,errors='raise')
        for i in g.index[values<0]: issues.append(dict(series_id=key[0],geography_id=key[1],period=d.loc[i,'period'],issue='negative_source_review',vintage_id=key[2]))
        delta=values.pct_change(fill_method=None).abs()
        for i in g.index[delta>1]: issues.append(dict(series_id=key[0],geography_id=key[1],period=d.loc[i,'period'],issue='change_over_100pct_review',vintage_id=key[2]))
    return pd.DataFrame(issues,columns=['series_id','geography_id','period','issue','vintage_id'])
