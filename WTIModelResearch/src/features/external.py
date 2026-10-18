"""Credential-free official responses, immutable caching and bounded transport."""
import json
import time
import re
import urllib.request
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor
from src.common import ROOT, sha, timestamp

RAW = ROOT / 'data/raw/external_signals'

def fetch(name, url, offline=False):
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / name
    meta = RAW / (name + '.json')
    if path.exists() and meta.exists():
        m = json.loads(meta.read_text(encoding='utf-8'))
        if m['url'] != url or sha(path) != m['sha256']:
            raise ValueError('Raw cache provenance/checksum mismatch: ' + name)
        return path
    if offline:
        raise FileNotFoundError('Required offline response missing: ' + name)
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={'User-Agent':'WTIModelResearch/2.0 (academic data audit)'})
            with urllib.request.urlopen(request, timeout=35) as response:
                body = response.read()
                headers = dict(response.headers)
                resolved = response.url
            if not body:
                raise ValueError('Empty response')
            break
        except Exception:
            if attempt == 2:
                raise
            time.sleep(attempt + 1)
    if path.exists():
        raise FileExistsError('Refusing to replace raw response ' + name)
    path.write_bytes(body)
    m = dict(url=url, resolved_url=resolved, retrieved_at=timestamp(), bytes=len(body),
             sha256=sha(path), headers=headers, vintage='latest retrieved revised history; not historical as-of')
    meta.write_text(json.dumps(m, indent=2), encoding='utf-8')
    return path

def collect(offline=False):
    docs = {
        'steo_bulk_index.html':'https://www.eia.gov/opendata/bulkfiles.php',
        'steo_report.html':'https://www.eia.gov/outlooks/steo/data.php',
        'steo_capacity_definition.html':'https://www.eia.gov/todayinenergy/detail.php?id=66904',
        'spot_definition.html':'https://www.eia.gov/dnav/pet/pet_pri_spt_s1_d.htm',
        'dollar_definition.html':'https://fred.stlouisfed.org/series/TWEXBMTH',
        'dollar_current_definition.html':'https://fred.stlouisfed.org/series/TWEXBGSMTH',
        'gpr_definition.html':'https://www.matteoiacoviello.com/gpr.htm',
        'cpb_release.html':'https://www.cpb.nl/en/world-trade-monitor/cpb-world-trade-monitor-july-2026',
    }
    jobs = {
        'STEO.zip':'https://www.eia.gov/opendata/bulk/STEO.zip',
        'gpr.xls':'https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls',
        'dollar.csv':'https://fred.stlouisfed.org/graph/fredgraph.csv?id=TWEXBMTH',
        'dollar_current.csv':'https://fred.stlouisfed.org/graph/fredgraph.csv?id=TWEXBGSMTH',
        'MCESTUS1.xls':'https://www.eia.gov/dnav/pet/hist_xls/MCESTUS1m.xls',
        'MGTSTUS1.xls':'https://www.eia.gov/dnav/pet/hist_xls/MGTSTUS1m.xls',
        'MDISTUS1.xls':'https://www.eia.gov/dnav/pet/hist_xls/MDISTUS1m.xls',
        'cushing_assessment.html':'https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=M_EPC0_SAX_YCUOK_MBBL&f=M',
    }
    errors = []
    def get(item):
        name, url = item
        try:
            fetch(name, url, offline)
            print('Cached ' + name, flush=True)
        except Exception as e:
            errors.append(dict(name=name, url=url, error_type=type(e).__name__, message=str(e)))
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(get, list(docs.items()) + list(jobs.items())))
    cpb = RAW / 'cpb_release.html'
    if cpb.exists():
        text = cpb.read_text(encoding='utf-8')
        links = re.findall(r'href=[\"\']([^\"\']+)', text)
        for name, suffix in [('cpb.xlsx','.xlsx'),('cpb_methodology.pdf','technical-description')]:
            matches = [v for v in links if suffix in v.lower()]
            if matches:
                get((name, urljoin(docs['cpb_release.html'], matches[0])))
    if not (RAW/'cpb.xlsx').exists():
        errors.append(dict(name='cpb.xlsx',message='No usable official workbook link from assessed release'))
    (RAW/'collection_status.json').write_text(json.dumps(errors,indent=2),encoding='utf-8')
    if offline and errors:
        raise ValueError('Incomplete offline cache: ' + str(errors))
    return errors

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(); parser.add_argument('--offline',action='store_true')
    collect(parser.parse_args().offline)
