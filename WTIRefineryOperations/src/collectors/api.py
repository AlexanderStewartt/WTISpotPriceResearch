"""Optional authenticated API pilot; exceptions never expose keys/responses."""
import os,json
from .store import Store

def fetch_series(series_id,frequency,store=None):
 key=os.getenv('EIA_API_KEY')
 if not key or key=='your_local_key_here':raise RuntimeError('Set EIA_API_KEY locally in .env or environment')
 store=store or Store();out=[];manifests=[];offset=0;total=None
 while True:
  params={'api_key':key,'frequency':frequency,'data[0]':'value','sort[0][column]':'period','sort[0][direction]':'asc','offset':offset,'length':5000}
  b,e=store.get('https://api.eia.gov/v2/seriesid/'+series_id,params)
  obj=json.loads(b);resp=obj.get('response',{});page=resp.get('data',[])
  n=int(resp.get('total',-1))
  if n<0 or (total is not None and total!=n):raise ValueError('API total unavailable or changed; retry fresh snapshot')
  total=n
  if not page and offset<total:raise ValueError('Incomplete API pagination')
  out.extend(page);manifests.append(e);offset+=len(page)
  if offset>=total:break
 if len(out)!=total or len({x['period'] for x in out})!=total:raise ValueError('API pagination duplicate/incomplete')
 return out,manifests
