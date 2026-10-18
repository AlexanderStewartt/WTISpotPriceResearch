"""Immutable local download cache. Never print HTTP errors or credential-bearing URLs."""
import hashlib,json,time,uuid,threading
from datetime import datetime,timezone
from pathlib import Path
import requests
from dotenv import load_dotenv
ROOT=Path(__file__).resolve().parents[2]
MANIFEST_LOCK=threading.Lock()
load_dotenv(ROOT/'.env',override=False)
def now(): return datetime.now(timezone.utc).isoformat()
def digest(b): return hashlib.sha256(b).hexdigest()
class Store:
 def __init__(self,refresh=False,namespace=None,timeout=(10,60),attempts=3):
  if namespace and (not namespace.replace('_','').isalnum()):raise ValueError('Invalid raw namespace')
  self.refresh=refresh;self.timeout=timeout;self.attempts=attempts;self.path=ROOT/'data/raw'
  if namespace:self.path=self.path/namespace
  self.path.mkdir(parents=True,exist_ok=True)
  self.entries=[json.loads(x) for x in (self.path/'manifest.jsonl').read_text().splitlines()] if (self.path/'manifest.jsonl').exists() else []
 def get(self,url,params=None):
  safe={k:v for k,v in (params or {}).items() if k.lower()!='api_key'}
  key=digest(json.dumps([url,safe],sort_keys=True).encode())
  matches=[e for e in self.entries if e['request_id']==key]
  if matches and not self.refresh:
   e=matches[-1];b=(ROOT/e['raw_file']).read_bytes()
   if digest(b)!=e['sha256']:raise ValueError('Cached raw checksum mismatch')
   return b,e
  for attempt in range(self.attempts):
   try:
    r=requests.get(url,params=params,timeout=self.timeout);r.raise_for_status();b=r.content;break
   except requests.RequestException:
    if attempt==self.attempts-1:raise RuntimeError(f'Official source request failed after {self.attempts} attempts') from None
    time.sleep(2**attempt)
  suffix='.json' if 'api.eia.gov' in url else Path(url.split('?')[0]).suffix
  if suffix not in ['.xls','.xlsx','.pdf','.csv','.json']:suffix='.html'
  name=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'_'+uuid.uuid4().hex[:12]+suffix
  rel=(self.path/name).relative_to(ROOT).as_posix();(ROOT/rel).write_bytes(b)
  e=dict(request_id=key,url=url,parameters=safe,retrieved_at=now(),raw_file=rel,sha256=digest(b),bytes=len(b),http_status=r.status_code)
  with MANIFEST_LOCK:
   with (self.path/'manifest.jsonl').open('a') as f:f.write(json.dumps(e)+'\n')
  self.entries.append(e);return b,e
