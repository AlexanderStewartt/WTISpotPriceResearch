import argparse,json
import pandas as pd
import yaml
from src.collectors.store import ROOT,Store
from src.collectors.eia import discover
from src.cleaning.normalize import parse_xls
from src.analysis.reports import outputs,validate

def main():
 parser=argparse.ArgumentParser();parser.add_argument('command',choices=['assess','pilot','collect','rebuild','api-pilot','archive-pilot']);parser.add_argument('--refresh',action='store_true');a=parser.parse_args();store=Store(a.refresh)
 if a.command=='assess':s=discover(store);print('Assessed official series:',len(s));return
 if a.command=='archive-pilot':
  from src.collectors.archives import pilot
  pilot(store);return
 specs=yaml.safe_load((ROOT/'config/sources.yaml').read_text(encoding='utf-8'))['series']
 if a.command=='api-pilot':
  from src.collectors.api import fetch_series
  rows,_=fetch_series('PET.WCRRIUS2.W','weekly',store);print('API pilot rows:',len(rows));return
 if a.command=='rebuild':
  entries=json.loads((ROOT/'data/processed/collection_index.json').read_text());frames=[parse_xls((ROOT/e['raw_file']).read_bytes(),s,e) for s,e in entries]
 else:
  if a.command=='collect':
   stamp=json.loads((ROOT/'notes/pilot_summary.json').read_text())
   if stamp['errors']:raise ValueError('National pilot has not passed')
  selected=[s for s in specs if s['geographic_id']=='US' and s['frequency'] in ['weekly','monthly']] if a.command=='pilot' else specs
  frames=[];entries=[]
  for s in selected:
   b,e=store.get(s['download_url']);frame=parse_xls(b,s,e);frames.append(frame);entries.append((s,e));print(s['series_id'],len(frame))
  if a.command=='pilot':
   df=pd.concat(frames,ignore_index=True);summary=validate(df);(ROOT/'notes/pilot_summary.json').write_text(json.dumps(summary,indent=2));print(summary);return
  (ROOT/'data/processed/collection_index.json').write_text(json.dumps(entries,indent=2))
 df=pd.concat(frames,ignore_index=True);summary=outputs(df);print(json.dumps(summary,indent=2))
 if summary['errors']:raise SystemExit(1)
if __name__=='__main__':main()
