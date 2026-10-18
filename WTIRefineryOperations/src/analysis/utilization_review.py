"""Targeted review; never rewrites reported core values."""
import json
import pandas as pd
from src.collectors.store import ROOT, Store, digest
from src.cleaning.normalize import parse_xls

def rounding_bounds(gross, capacity, published):
    """Sensitivity under nearest 1 kb/d and nearest 0.1 percent rounding.

    This assumption is a diagnostic, not evidence of EIA's internal precision.
    """
    if capacity <= .5:
        raise ValueError('Nonpositive lower capacity bound')
    low = (gross-.5)/(capacity+.5)*100
    high = (gross+.5)/(capacity-.5)*100
    return low, high, low <= published+.05 and high >= published-.05

def run(refresh=False, offline=False):
    import yaml
    specs = yaml.safe_load((ROOT/'config/sources.yaml').read_text())['series']
    selected = [s for s in specs if s['geographic_id']=='PADD4' and s['frequency']=='monthly' and s['measurement'] in ['gross_inputs','operable_capacity','utilization']]
    index_path=ROOT/'data/processed/utilization_review_index.json'
    if offline:
        entries=json.loads(index_path.read_text())
    else:
        store=Store(refresh,namespace='utilization_review')
        entries=[(s,store.get(s['download_url'])[1]) for s in selected]
        for url in ['https://www.eia.gov/dnav/pet/TblDefs/pet_pnp_unc_tbldef2.asp','https://www.eia.gov/petroleum/supply/monthly/pdf/psmnotes.pdf']:
            store.get(url)
        index_path.write_text(json.dumps(entries,indent=2))
    frames=[]
    for s,e in entries:
        b=(ROOT/e['raw_file']).read_bytes()
        if digest(b)!=e['sha256']:raise ValueError('Review checksum mismatch')
        frames.append(parse_xls(b,s,e))
    fresh=pd.concat(frames);core=pd.read_csv(ROOT/'data/processed/latest_history.csv',low_memory=False)
    periods=['1997-08','2002-06','2005-02','2005-11','2006-01','2007-11'];rows=[]
    for period in periods:
        f=fresh[fresh.observation_period==period].set_index('measurement_id')
        old=core[(core.geographic_id=='PADD4')&(core.frequency=='monthly')&(core.observation_period==period)].set_index('measurement_id')
        g,c,u=[float(f.loc[m,'original_value']) for m in ['gross_inputs','operable_capacity','utilization']]
        low,high,compatible=rounding_bounds(g,c,u)
        rows.append(dict(geographic_id='PADD4',observation_period=period,gross_inputs_kbd=g,operable_capacity_kb_calendar_day=c,published_utilization_percent=u,ratio_percent=g/c*100,residual_percentage_points=g/c*100-u,nearest_rounding_ratio_low=low,nearest_rounding_ratio_high=high,nearest_rounding_compatible=compatible,source_values_match_existing=all(float(old.loc[m,'original_value'])==float(f.loc[m,'original_value']) for m in f.index),classification='rounding_compatible_not_proven' if compatible else 'unresolved_source_inconsistency_not_explained_by_nearest_rounding',raw_files=';'.join(f.raw_file),raw_sha256=';'.join(f.raw_sha256),source_series_ids=';'.join(f.source_series_id)))
    pd.DataFrame(rows).to_csv(ROOT/'data/processed/targeted_utilization_review.csv',index=False)
    return rows

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('command',choices=['collect','rebuild']);p.add_argument('--refresh',action='store_true');a=p.parse_args()
    rows=run(a.refresh,a.command=='rebuild')
    print(json.dumps(dict(reviewed=len(rows),source_values_match=all(r['source_values_match_existing'] for r in rows),nearest_rounding_compatible=sum(r['nearest_rounding_compatible'] for r in rows)),indent=2))
