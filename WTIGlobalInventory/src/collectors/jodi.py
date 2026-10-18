"""Credential-free official JODI downloads, immutable raw versions and manifests."""
import hashlib
import json
import time
from threading import RLock
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / 'data/raw/jodi'
DOWNLOADS = 'https://www.jodidata.org/oil/database/data-downloads.aspx'
MANIFEST_LOCK = RLock()


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            href = dict(attrs).get('href')
            if href:
                self.links.append(href)


def manifests():
    path = RAW / 'manifest.jsonl'
    with MANIFEST_LOCK:
        return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()] if path.exists() else []


def verify(m):
    path = (ROOT / m['raw_file']).resolve()
    if not path.is_relative_to(RAW.resolve()):
        raise ValueError('JODI raw reference outside its raw directory')
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(chunk)
    if digest.hexdigest() != m['sha256'] or path.stat().st_size != m['bytes']:
        raise ValueError('JODI raw integrity failed: ' + m['raw_file'])
    return path


def fetch(url, kind, refresh=False):
    parts = urlsplit(url)
    if parts.scheme != 'https' or parts.hostname != 'www.jodidata.org' or parts.username or parts.password:
        raise ValueError('Only public official HTTPS JODI downloads are allowed')
    if any(token in parts.query.lower() for token in ['key', 'token', 'password']):
        raise ValueError('Credentials are not allowed in JODI downloads')
    old = [m for m in manifests() if m['url'] == url]
    if old and not refresh:
        verify(old[-1])
        return old[-1]
    RAW.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc)
    tmp = RAW / (stamp.strftime('%Y%m%dT%H%M%S%fZ') + '.part')
    session = requests.Session()
    session.headers['User-Agent'] = 'WTIGlobalInventory research collector (official public downloads)'
    try:
        for attempt in range(3):
            try:
                with session.get(url, stream=True, timeout=(10, 60), allow_redirects=False) as response:
                    response.raise_for_status()
                    if response.status_code != 200:
                        raise ValueError('Unexpected download status or redirect')
                    digest = hashlib.sha256()
                    size = 0
                    with tmp.open('wb') as f:
                        for chunk in response.iter_content(1024 * 1024):
                            f.write(chunk)
                            digest.update(chunk)
                            size += len(chunk)
                    content_type = response.headers.get('Content-Type', '')
                    last_modified = response.headers.get('Last-Modified', '')
                    etag = response.headers.get('ETag', '')
                    expected_size = response.headers.get('Content-Length')
                    if expected_size and not response.headers.get('Content-Encoding') and size != int(expected_size):
                        raise ValueError('Incomplete HTTP response')
                break
            except (requests.RequestException, ValueError):
                if tmp.exists(): tmp.unlink()
                if attempt == 2:
                    raise RuntimeError('JODI download failed after three bounded attempts: ' + parts.path) from None
                time.sleep(2 ** attempt)
        digest = digest.hexdigest()
        suffix = Path(parts.path).suffix or '.html'
        path = RAW / (stamp.strftime('%Y%m%dT%H%M%S%fZ') + '_' + digest[:12] + suffix)
        tmp.rename(path)
        m = dict(source='JODI-Oil', url=url, kind=kind, retrieved_at=datetime.now(timezone.utc).isoformat(),
                 raw_file=path.relative_to(ROOT).as_posix(), sha256=digest, bytes=size,
                 http_status=200, content_type=content_type, http_last_modified=last_modified, etag=etag)
        with MANIFEST_LOCK:
            with (RAW / 'manifest.jsonl').open('a', encoding='utf-8') as f:
                f.write(json.dumps(m) + '\n')
        return m
    finally:
        session.close()
        if tmp.exists(): tmp.unlink()


def page_links(m):
    parser = Links()
    parser.feed(verify(m).read_text(encoding='utf-8', errors='replace'))
    return list(dict.fromkeys(urljoin(m['url'], href) for href in parser.links))
