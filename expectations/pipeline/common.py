"""Shared immutable contract, chunking, and cloud batch queue utilities."""
import hashlib, json, re, sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL = 'Qwen/Qwen3-4B-Instruct-2507'
REVISION = 'cdbee75f17c01a7cc42f958dc650907174af0554'
CONTEXT = 16384
OUTPUT = 4096

def now(): return datetime.now(timezone.utc).isoformat()
def digest(value):
    if not isinstance(value,bytes): value=value.encode('utf-8')
    return hashlib.sha256(value).hexdigest()
def canonical(value): return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def normalize(text): return re.sub(r'\s+',' ',text).strip()
def atomic_json(path, value):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); tmp.replace(path)
def contract():
    folder=ROOT/'contract'
    return ((folder/'prompt.txt').read_text(encoding='utf-8'),
            json.loads((folder/'schema.json').read_text(encoding='utf-8')),
            json.loads((folder/'catalog.json').read_text(encoding='utf-8')))
def messages(request):
    prompt,_,_=contract()
    return [{'role':'system','content':prompt},{'role':'user','content':canonical(request)}]

def chat_tokens(tokenizer, msg):
    # New Transformers versions may return a BatchEncoding rather than token IDs.
    rendered=tokenizer.apply_chat_template(msg,tokenize=False,add_generation_prompt=True)
    return len(tokenizer.encode(rendered,add_special_tokens=False))

def split_text(text, tokenizer, limit=2200):
    """Keep paragraphs together; split oversized ones without dropping characters.

    Returned primary spans partition the normalized body exactly, except boundary
    whitespace. No overlap is counted as an additional primary span.
    """
    paragraphs=[normalize(p) for p in re.split(r'\n\s*\n',text) if normalize(p)]
    units=[]
    for paragraph in paragraphs:
        rest=paragraph
        while len(tokenizer.encode(rest,add_special_tokens=False))>limit:
            lo,hi=1,len(rest)
            while lo<hi:
                mid=(lo+hi+1)//2
                if len(tokenizer.encode(rest[:mid],add_special_tokens=False))<=limit: lo=mid
                else: hi=mid-1
            if lo<1: raise ValueError('Tokenizer cannot fit one character')
            cut=lo
            boundaries=[m.end() for m in re.finditer(r'[.!?。！？]\s+|\s+',rest[:lo])]
            if boundaries and boundaries[-1]>lo//2: cut=boundaries[-1]
            units.append(rest[:cut].strip()); rest=rest[cut:].strip()
        if rest: units.append(rest)
    chunks=[]; current=''
    for unit in units:
        candidate=(current+' '+unit).strip()
        if current and len(tokenizer.encode(candidate,add_special_tokens=False))>limit:
            chunks.append(current); current=unit
        else: current=candidate
    if current: chunks.append(current)
    assert normalize(' '.join(chunks))==normalize(text), 'Chunk coverage mismatch'
    return chunks

def open_queue(path):
    db=sqlite3.connect(path,timeout=30)
    db.row_factory=sqlite3.Row
    db.execute('pragma journal_mode=WAL')
    db.executescript('''
    CREATE TABLE IF NOT EXISTS jobs(
      id TEXT PRIMARY KEY, document_id TEXT, request_json TEXT NOT NULL,
      input_tokens INTEGER, status TEXT NOT NULL DEFAULT 'pending', attempts INTEGER NOT NULL DEFAULT 0,
      token TEXT, worker TEXT, lease_until REAL, parent TEXT, error TEXT,
      updated TEXT, outcome TEXT);
    CREATE TABLE IF NOT EXISTS results(
      job_id TEXT PRIMARY KEY REFERENCES jobs(id), payload_json TEXT NOT NULL,
      diagnostics_json TEXT NOT NULL, usage_json TEXT NOT NULL, seconds REAL NOT NULL);
    CREATE TABLE IF NOT EXISTS attempts(
      id INTEGER PRIMARY KEY,job_id TEXT, attempt INTEGER, status TEXT, error TEXT, seconds REAL, created TEXT);
    CREATE INDEX IF NOT EXISTS jobs_status ON jobs(status);
    ''')
    return db

def queue_snapshot(db):
    counts=dict(db.execute('select status,count(*) from jobs group by status').fetchall())
    usage=[json.loads(r[0]) for r in db.execute('select usage_json from results')]
    return {'updated_at_utc':now(),'jobs':counts,
      'successful_results':db.execute('select count(*) from results').fetchone()[0],
      'attempts':db.execute('select count(*) from attempts').fetchone()[0],
      'prompt_tokens':sum(u.get('prompt_tokens',0) for u in usage),
      'completion_tokens':sum(u.get('completion_tokens',0) for u in usage),
      'candidate_signals':sum(len(json.loads(r[0])['signals']) for r in db.execute('select payload_json from results'))}

def progress_metrics(snapshot, elapsed):
    complete=snapshot['jobs'].get('complete',0)
    pending=snapshot['jobs'].get('pending',0)+snapshot['jobs'].get('running',0)
    rate=complete*3600/max(elapsed,1)
    return {'elapsed_seconds':elapsed,'successful_jobs_per_hour':round(rate,2),
            'estimated_remaining_seconds':round(pending*3600/rate) if rate and elapsed>30 else None}

def validate_payload(payload, request, schema):
    """Structural validation and literal quote diagnostics; never semantic review."""
    import jsonschema
    jsonschema.validate(payload,schema)
    passages={p['passage_id']:normalize(p['text']) for p in request['passages']}
    diagnostics=[]
    for i,signal in enumerate(payload['signals']):
        primary=False
        for e in signal['evidence']:
            pid=e['passage_id']
            if pid not in passages or normalize(e['quote']) not in passages.get(pid,''):
                diagnostics.append({'signal':i,'code':'evidence_not_literal','passage_id':pid})
            if pid==request['primary_passage_id']: primary=True
        if not primary: diagnostics.append({'signal':i,'code':'no_primary_evidence'})
    return diagnostics
