"""Versioned, credential-free official download transport."""
from pathlib import Path
import hashlib, json, time
from datetime import datetime, timezone
import requests
ROOT = Path(__file__).resolve().parents[2]
def fetch(source, url, offline=False, refresh=False, data=None):
    folder = ROOT / 'data/raw' / source
    folder.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256((url+json.dumps(data,sort_keys=True)).encode()).hexdigest()[:16]
    manifests = sorted(folder.glob(key + '_*.manifest.json'))
    if manifests and not refresh:
        m = json.loads(manifests[-1].read_text())
        p = ROOT / m['raw_file']
        if hashlib.sha256(p.read_bytes()).hexdigest() != m['sha256']: raise ValueError('Raw integrity failure')
        return p, m
    if offline: raise FileNotFoundError('No cached download: ' + url)
    for attempt in range(3):
        try:
            r = requests.post(url,data=data,timeout=(15,90)) if data else requests.get(url, timeout=(15,90))
            r.raise_for_status(); break
        except requests.RequestException:
            if attempt == 2: raise
            time.sleep(2 ** attempt)
    stamp = datetime.now(timezone.utc)
    name = key + '_' + stamp.strftime('%Y%m%dT%H%M%S%fZ')
    suffix = Path(url.split('?')[0]).suffix or '.html'
    p = folder / (name + suffix); p.write_bytes(r.content)
    m = dict(url=url, method='POST' if data else 'GET', request_fields=data, retrieved_at=stamp.isoformat(), raw_file=p.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(r.content).hexdigest(), bytes=len(r.content), http_last_modified=r.headers.get('Last-Modified'), http_date=r.headers.get('Date'))
    (folder / (name+'.manifest.json')).write_text(json.dumps(m,indent=2))
    return p,m
