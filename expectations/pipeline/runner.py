"""Cloud controller: persistent queue, batched endpoints, fenced retries, metadata-only status."""
import argparse,concurrent.futures,contextlib,json,os,secrets,signal,time
from pathlib import Path
import requests
from common import *

MAX_ATTEMPTS=3
REQUEST_SECONDS=600

@contextlib.contextmanager
def controller_lock(path):
    with open(path,'a+b') as f:
        f.seek(0); f.write(b'0');f.flush();f.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError: raise RuntimeError('Another controller already owns this output directory')
        try:yield
        finally:
            if os.name=='nt':msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(f.fileno(),fcntl.LOCK_UN)

def endpoint_headers(ep):
    key=os.environ.get(ep.get('key_env','QWEN_API_KEY'))
    if not key:raise ValueError('Missing endpoint authentication environment variable')
    return {'Authorization':'Bearer '+key}

def preflight_endpoint(ep):
    base=ep['url'].rstrip('/')
    if not base.startswith('https://') and not base.startswith(('http://127.0.0.1:','http://localhost:')):
        raise ValueError('Remote inference requires HTTPS')
    body={'model':'qwen-batch','messages':[{'role':'user','content':'ready'}],'max_tokens':1}
    bad=requests.post(base+'/v1/chat/completions',json=body,timeout=20)
    if bad.status_code not in (401,403):raise RuntimeError('Endpoint accepted an unauthenticated inference request')
    r=requests.get(base+'/v1/models',headers=endpoint_headers(ep),timeout=30);r.raise_for_status()
    if 'qwen-batch' not in [m['id'] for m in r.json()['data']]:raise RuntimeError('Expected model alias missing')

def infer(ep, job):
    started=time.monotonic(); raw=''; usage={};finish=None
    record={'job_id':job['id'],'attempt':job['attempts'],'worker':ep['name'],'started_at_utc':now()}
    try:
        request=json.loads(job['request_json']);_,schema,_=contract()
        msg=messages(request);base=ep['url'].rstrip('/');headers=endpoint_headers(ep)
        # Check the deployed tokenizer/template, not an approximate word count.
        r=requests.post(base+'/tokenize',headers=headers,
            json={'model':'qwen-batch','messages':msg,'add_generation_prompt':True},timeout=30)
        r.raise_for_status(); tokens=r.json()['count']
        record['actual_input_tokens']=tokens
        if tokens+OUTPUT+512>CONTEXT:
            record.update(status='split',error='context_overflow');return record
        body={'model':'qwen-batch','messages':msg,'temperature':0,'seed':42,'max_tokens':OUTPUT,
              'stream':True,'stream_options':{'include_usage':True},
              'response_format':{'type':'json_schema','json_schema':{'name':'oil_packets_v5','strict':True,'schema':schema}}}
        with requests.post(base+'/v1/chat/completions',headers=headers,json=body,stream=True,timeout=(15,45)) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if time.monotonic()-started>REQUEST_SECONDS:raise TimeoutError('request_deadline')
                if not line.startswith(b'data: '):continue
                if line==b'data: [DONE]':break
                event=json.loads(line[6:])
                if event.get('usage'):usage=event['usage']
                for choice in event.get('choices',[]):
                    raw+=choice.get('delta',{}).get('content') or ''
                    finish=choice.get('finish_reason') or finish
                if len(raw)>2000000:raise ValueError('response_size_limit')
        if finish=='length':record.update(status='split',error='output_truncated')
        elif finish!='stop':record.update(status='retry',error='incomplete_response')
        else:
            payload=json.loads(raw);diagnostics=validate_payload(payload,request,schema)
            record.update(status='complete',payload=payload,diagnostics=diagnostics,
                          outcome='nonempty' if payload['signals'] else 'empty')
    except TimeoutError:
        # A live response that grows beyond the wall deadline needs smaller
        # primary sections, not repeated ten-minute attempts or endpoint shutdown.
        record.update(status='split' if raw else 'retry',error='request_wall_deadline')
    except Exception as e:
        # Exception details can contain source payloads or passwords. Only a class/code reaches status.
        record.update(status='retry',error=type(e).__name__)
    finally:
        record.update(seconds=time.monotonic()-started,raw_response=raw,usage=usage,finish_reason=finish)
    return record

def initialize(db, inputs, output):
    expected= json.loads((inputs/'preflight.json').read_text(encoding='utf-8'))
    if digest((inputs/'manifest.jsonl').read_bytes())!=expected['manifest_sha256']:
        raise ValueError('Frozen manifest hash mismatch')
    for n,h in expected['contract_hashes'].items():
        if digest((ROOT/'contract'/n).read_bytes())!=h:raise ValueError('Frozen contract hash mismatch')
    existing=output/'run.json'
    identity={'manifest_sha256':expected['manifest_sha256'],'contract_hashes':expected['contract_hashes'],
              'model':MODEL,'revision':REVISION,'context':CONTEXT,'output_tokens':OUTPUT,'precision':'bfloat16'}
    if existing.exists() and json.loads(existing.read_text(encoding='utf-8'))!=identity:
        raise ValueError('Output directory belongs to a different run')
    atomic_json(existing,identity)
    for line in (inputs/'manifest.jsonl').read_text(encoding='utf-8').splitlines():
        j=json.loads(line)
        db.execute('insert or ignore into jobs(id,document_id,request_json,input_tokens,updated) values(?,?,?,?,?)',
            (j['id'],j['document_id'],canonical(j['request']),j['input_tokens'],now()))
    # The kernel lock proves the previous controller is gone. Fence its work now,
    # rather than spending GPU minutes waiting for dead leases to expire.
    db.execute("update jobs set status=case when attempts>=? then 'failed' else 'pending' end,token=null,lease_until=null,worker=null,error='controller_restart' where status='running'",(MAX_ATTEMPTS,))
    db.commit()

def claim(db, worker, lease_seconds=REQUEST_SECONDS+180):
    db.execute('begin immediate')
    try:
        db.execute("update jobs set status=case when attempts>=? then 'failed' else 'pending' end,token=null,worker=null,error='expired_lease' where status='running' and lease_until<?",(MAX_ATTEMPTS,time.time()))
        row=db.execute("select * from jobs where status='pending' and attempts<? order by input_tokens desc,id limit 1",(MAX_ATTEMPTS,)).fetchone()
        if row is None:db.commit();return None
        token=secrets.token_hex(16)
        db.execute("update jobs set status='running',attempts=attempts+1,token=?,worker=?,lease_until=?,updated=? where id=?",
            (token,worker,time.time()+lease_seconds,now(),row['id']))
        result=dict(db.execute('select * from jobs where id=?',(row['id'],)).fetchone());db.commit();return result
    except:db.rollback();raise

def split_request(job, tokenizer):
    req=json.loads(job['request_json']);pid=req['primary_passage_id']
    primary=next(p['text'] for p in req['passages'] if p['passage_id']==pid)
    if len(primary)<160:raise ValueError('minimum_split_size')
    center=len(primary)//2
    candidates=[m.end() for m in re.finditer(r'[.!?。！？]\s+|\s+',primary)]
    cut=min((x for x in candidates if len(primary)//4<x<3*len(primary)//4),key=lambda x:abs(x-center),default=center)
    texts=[primary[:cut].strip(),primary[cut:].strip()]
    assert normalize(' '.join(texts))==normalize(primary)
    children=[]
    for i,text in enumerate(texts):
        child=json.loads(canonical(req));childpid=int(digest(job['id']+f':{i}')[:7],16)+1000000
        child['split_depth']=req.get('split_depth',0)+1
        child['primary_passage_id']=childpid
        child['passages']=[p for p in child['passages'] if p['passage_id']!=pid]
        child['passages'].append({'passage_id':childpid,'text':text})
        count=chat_tokens(tokenizer,messages(child))
        children.append(('j-'+digest(canonical(child))[:28],canonical(child),count))
    return children

def accept(db, job, result, tokenizer):
    """Fencing token prevents expired/retried jobs accepting stale or duplicate writes."""
    db.execute('begin immediate')
    try:
        row=db.execute('select status,token from jobs where id=?',(job['id'],)).fetchone()
        if not row or row['status']!='running' or row['token']!=job['token']:
            db.rollback();return False
        status=result['status'];error=result.get('error')
        if status=='complete':
            db.execute('insert into results values(?,?,?,?,?)',(job['id'],canonical(result['payload']),
              canonical(result['diagnostics']),canonical(result['usage']),result['seconds']))
        elif status=='split':
            try:
                if job['attempts']>=MAX_ATTEMPTS or json.loads(job['request_json']).get('split_depth',0)>=8:raise ValueError('split_limit')
                children=split_request(job,tokenizer)
                for cid,req,count in children:
                    db.execute('insert or ignore into jobs(id,document_id,request_json,input_tokens,parent,updated) values(?,?,?,?,?,?)',
                               (cid,job['document_id'],req,count,job['id'],now()))
                status='split'
            except Exception as e:status='failed';error=type(e).__name__
        else:status='failed' if job['attempts']>=MAX_ATTEMPTS else 'pending'
        db.execute('update jobs set status=?,token=null,lease_until=null,error=?,updated=?,outcome=? where id=?',
                   (status,error,now(),result.get('outcome'),job['id']))
        db.execute('insert into attempts(job_id,attempt,status,error,seconds,created) values(?,?,?,?,?,?)',
                   (job['id'],job['attempts'],status,error,result['seconds'],now()))
        db.commit();return True
    except:db.rollback();raise

def export(db, output):
    target=output/'packets.jsonl';tmp=target.with_suffix('.jsonl.tmp')
    with tmp.open('w',encoding='utf-8') as f:
        for r in db.execute('select j.id,j.document_id,j.request_json,r.payload_json,r.diagnostics_json from jobs j join results r on r.job_id=j.id order by j.id'):
            req=json.loads(r['request_json'])
            for ordinal,packet in enumerate(json.loads(r['payload_json'])['signals']):
                f.write(canonical({'packet_id':r['id']+f':{ordinal+1}', 'document_id':r['document_id'],
                  'job_id':r['id'],'packet':packet,'source_url':req.get('source_url'),
                  'publication_date':req.get('publication_date'),'publication_time':req.get('publication_time'),
                  'diagnostics':json.loads(r['diagnostics_json']),'review_status':'unreviewed','ml_ready':False})+'\n')
    tmp.replace(target)
    atomic_json(output/'exceptions.json',[dict(r) for r in db.execute("select id,document_id,status,attempts,error from jobs where status='failed'")])

def run(fleet, inputs, output, minutes=300, limit=None, preflight=True):
    from transformers import AutoTokenizer
    # Use the same pinned repository tokenizer as the server. Locally re-saved
    # metadata from newer Transformers can be incompatible with the serving image.
    tokenizer=AutoTokenizer.from_pretrained(MODEL,revision=REVISION,trust_remote_code=False)
    output.mkdir(parents=True,exist_ok=True)
    endpoints=fleet['endpoints']
    if not endpoints or len({e['name'] for e in endpoints})!=len(endpoints):raise ValueError('Endpoints need unique names')
    if any(not 1<=e.get('concurrency',4)<=32 for e in endpoints):raise ValueError('Invalid concurrency')
    stopped=False
    def stop(*_):
        nonlocal stopped
        stopped=True
    for sig in [signal.SIGINT,signal.SIGTERM]:signal.signal(sig,stop)
    started=time.monotonic();deadline=started+minutes*60 if minutes>0 else float('inf')
    with controller_lock(output/'controller.lock'):
        db=open_queue(output/'queue.sqlite');initialize(db,inputs,output)
        try:
            if preflight:
                for ep in endpoints:preflight_endpoint(ep)
            active={};submitted=0;last_status=0;next_endpoint={e['name']:0. for e in endpoints};recent_failures={e['name']:0 for e in endpoints}
            with concurrent.futures.ThreadPoolExecutor(max_workers=sum(e.get('concurrency',4) for e in endpoints)) as pool:
                while True:
                    stop_path=output/'STOP'
                    quitting=stopped or stop_path.exists() or time.monotonic()>=deadline or (limit is not None and submitted>=limit)
                    for ep in endpoints:
                        if quitting or time.monotonic()<next_endpoint[ep['name']]:continue
                        slots=ep.get('concurrency',4)-sum(e['name']==ep['name'] for e,_ in active.values())
                        for _ in range(slots):
                            if limit is not None and submitted>=limit:break
                            job=claim(db,ep['name'])
                            if job is None:break
                            active[pool.submit(infer,ep,job)]=(ep,job);submitted+=1
                    done,_=concurrent.futures.wait(active,timeout=1,return_when=concurrent.futures.FIRST_COMPLETED) if active else (set(),set())
                    for fut in done:
                        ep,job=active.pop(fut)
                        result=fut.result()
                        atomic_json(output/'raw'/f"{job['id']}-attempt-{job['attempts']}.json",result)
                        accept(db,job,result,tokenizer)
                        if result['status']=='retry':
                            recent_failures[ep['name']]+=1
                            next_endpoint[ep['name']]=time.monotonic()+min(120,5*2**min(recent_failures[ep['name']],5))
                            # Stop assigning on infrastructure failure instead of exhausting the whole corpus.
                            if recent_failures[ep['name']]>=3:stopped=True
                        else:recent_failures[ep['name']]=0
                    if time.monotonic()-last_status>=30:
                        snapshot=queue_snapshot(db);snapshot.update(progress_metrics(snapshot,time.monotonic()-started))
                        snapshot.update(active_requests=len(active),phase='draining' if quitting else 'running')
                        atomic_json(output/'status.json',snapshot)
                        export(db,output);db.execute('pragma wal_checkpoint(PASSIVE)')
                        print(canonical(snapshot),flush=True);last_status=time.monotonic()
                    remaining=db.execute("select count(*) from jobs where status in ('pending','running')").fetchone()[0]
                    if not active and (quitting or stopped or remaining==0):break
                    if not active:time.sleep(1)
            export(db,output)
            final=queue_snapshot(db)
            pending=final['jobs'].get('pending',0)+final['jobs'].get('running',0)
            final.update(phase='paused' if pending else ('finished_with_errors' if final['jobs'].get('failed') else 'complete'),elapsed_seconds=time.monotonic()-started,semantic_accuracy_measured=False)
            atomic_json(output/'status.json',final);print(canonical(final),flush=True)
        finally:
            db.execute('pragma wal_checkpoint(TRUNCATE)');db.close()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--fleet',type=Path,required=True)
    ap.add_argument('--inputs',type=Path,default=ROOT/'inputs');ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--minutes',type=float,default=300);ap.add_argument('--limit',type=int)
    a=ap.parse_args()
    if a.minutes<0 or (a.limit is not None and a.limit<1):ap.error('Nonnegative minutes required; zero means run until the queue finishes')
    run(json.loads(a.fleet.read_text(encoding='utf-8')),a.inputs,a.output,a.minutes,a.limit)

if __name__=='__main__':main()
