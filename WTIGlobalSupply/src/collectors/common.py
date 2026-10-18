"""Untouched, content-addressed responses and safe request manifests."""
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[2]

def utc():
    return datetime.now(timezone.utc).isoformat()

class Client:
    def __init__(self, source, refresh=False):
        self.folder = ROOT / 'data' / 'raw' / source
        self.folder.mkdir(parents=True, exist_ok=True)
        self.refresh = refresh
        self.session = requests.Session()
        self.session.headers['User-Agent'] = 'WTIGlobalSupply historical research collector/0.1'

    def get(self, url, params=None, suffix='.json'):
        params = params or {}
        safe = {k: v for k, v in params.items() if 'key' not in k.lower()}
        identity = json.dumps([url, safe], sort_keys=True)
        request_id = hashlib.sha256(identity.encode()).hexdigest()[:20]
        cache = self.folder / (request_id + '.cache.json')
        if cache.exists() and not self.refresh:
            meta = json.loads(cache.read_text())
            path = ROOT / meta['raw_path']
            body = path.read_bytes()
            if hashlib.sha256(body).hexdigest() != meta['sha256']:
                raise ValueError('Cache checksum mismatch')
            return body, meta
        for attempt in range(4):
            try:
                response = self.session.get(url, params=params, timeout=(10, 60))
                body = response.content
                digest = hashlib.sha256(body).hexdigest()
                path = self.folder / (digest + suffix)
                if not path.exists():
                    path.write_bytes(body)
                meta = {'url': url, 'params': safe, 'retrieved_at': utc(),
                        'sha256': digest, 'raw_path': path.relative_to(ROOT).as_posix(),
                        'http_status':response.status_code,
                        'http_last_modified': response.headers.get('Last-Modified'),
                        'content_type': response.headers.get('Content-Type')}
                (self.folder / (digest + '.manifest.json')).write_text(json.dumps(meta, indent=2))
                if response.status_code == 429 or response.status_code >= 500:
                    if attempt < 3:
                        time.sleep(min(2 ** attempt, 8))
                        continue
                if response.status_code >= 400:
                    raise RuntimeError(f'HTTP {response.status_code} from {url} (request details suppressed)')
                cache.write_text(json.dumps(meta, indent=2))
                return body, meta
            except (requests.Timeout, requests.ConnectionError):
                if attempt == 3:
                    raise RuntimeError(f'Network failure after four attempts: {url}') from None
                time.sleep(min(2 ** attempt, 8))
            except requests.RequestException:
                raise RuntimeError(f'Request failure: {url} (details suppressed)') from None
        raise RuntimeError('Retry limit exhausted')

def pages(client, url, params, page_size=5000, facets=False):
    """EIA offset pagination; fail on truncation or changing totals."""
    offset, expected = 0, None
    for _ in range(1000):
        query = dict(params, offset=offset, length=page_size)
        body, meta = client.get(url, query)
        payload = json.loads(body)
        if 'error' in payload:
            raise RuntimeError('EIA API error; inspect ignored local raw response')
        response = payload['response']
        total = int(response['totalFacets' if facets else 'total'])
        if expected is not None and total != expected:
            raise ValueError('EIA total changed during pagination; refresh and retry')
        expected = total
        rows = response['facets' if facets else 'data']
        if not rows and offset < total:
            raise ValueError('Empty page before expected total')
        yield rows, meta
        offset += len(rows)
        if offset >= total:
            if offset != total:
                raise ValueError('EIA returned more rows than total')
            return
    raise ValueError('Pagination bound exceeded')
