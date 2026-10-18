"""Official download collector; no credentials needed for the chosen transport."""
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[2]

def load_env():
    import os
    path = ROOT / '.env'
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip().startswith('EIA_API_KEY='):
                os.environ.setdefault('EIA_API_KEY', line.split('=', 1)[1].strip().strip('\"\''))

def manifests():
    path = ROOT / 'data/raw/manifest.jsonl'
    return [json.loads(s) for s in path.read_text().splitlines()] if path.exists() else []

def fetch(url, kind, series='', refresh=False):
    # Only allow public official URLs: manifest/logs cannot accidentally contain keys.
    if not url.startswith('https://www.eia.gov/') or 'api_key' in url.lower():
        raise ValueError('Only credential-free official download URLs are supported')
    old = [m for m in manifests() if m['url'] == url]
    if old and not refresh:
        m = old[-1]
        verify(m)
        return m
    for attempt in range(3):
        try:
            response = requests.get(url, timeout=(10, 60))
            response.raise_for_status()
            break
        except requests.RequestException:
            if attempt == 2:
                raise RuntimeError('Official download failed after three attempts') from None
            time.sleep(2 ** attempt)
    stamp = datetime.now(timezone.utc)
    digest = hashlib.sha256(response.content).hexdigest()
    suffix = Path(url.split('?')[0]).suffix or '.html'
    name = f"{stamp.strftime('%Y%m%dT%H%M%S%fZ')}_{digest[:12]}{suffix}"
    path = ROOT / 'data/raw' / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(response.content)
    m = dict(url=url, kind=kind, series_id=series, retrieved_at=stamp.isoformat(),
             raw_file=path.relative_to(ROOT).as_posix(), sha256=digest,
             bytes=len(response.content), status=response.status_code)
    with (path.parent / 'manifest.jsonl').open('a', encoding='utf-8') as f:
        f.write(json.dumps(m) + '\n')
    return m

def verify(m):
    b = (ROOT / m['raw_file']).read_bytes()
    if len(b) != m['bytes'] or hashlib.sha256(b).hexdigest() != m['sha256']:
        raise ValueError('Raw integrity check failed: ' + m['raw_file'])
