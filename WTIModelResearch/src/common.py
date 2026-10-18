import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]

def config(name):
    # JSON is a YAML subset, avoiding a separate YAML dependency.
    return json.loads((ROOT / 'config' / f'{name}.yaml').read_text(encoding='utf-8'))

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

def timestamp():
    return datetime.now(timezone.utc).isoformat()

def write_json(path, value):
    (ROOT / path).write_text(json.dumps(value, indent=2, ensure_ascii=False, default=str), encoding='utf-8')
