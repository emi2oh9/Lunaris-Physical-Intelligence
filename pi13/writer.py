import json,gzip,time,os,shutil,fcntl,math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from simulation.source import ROOT,digest,MANIFEST
from qualification.controlled import Scenario,Controlled,reference
from pilot.design import load,sha
from pi12.control import shape
from pi121.readiness import contract,resume,CAP,RESERVE,VERSION

BASE=ROOT/'datasets'/VERSION
OUT=ROOT/'results/pi13'
C=json.loads((ROOT/'results/pi121/contract.json').read_text())
HASH=sha(C)
SCHEMA='PI13-state36-position7-1'
ROWS={str(r['config']['seed']):r for r in load()['rows'] if not r['pilot']}


def require(ok,key):
    if not ok:
        raise ValueError(key)


def check(row,base):
    key=str(row['config']['seed'])
    if base.resolve()==BASE.resolve():
        require(key in ROWS and sha(row)==C['eligible'][key]['hash'],key)
    else:
        require(row['group']=='disposable' and row['split']=='fixture' and int(key)>=900000,'fixture')
    return base/row['split']/key


def capacity(used,free,need):
    require(used+need<=CAP and free-need>=RESERVE,'capacity')


def episode(row,base=BASE,interrupt=False):
    target=check(row,base)
    target.parent.mkdir(exist_ok=True,parents=True)
    if target.exists():
        raise FileExistsError(target)
    tmp=target.with_suffix('.partial')
    tmp.mkdir()
    c=Scenario(**row['config'])
    start=time.perf_counter()
    env=Controlled(c)
    obs,_=env.reset()
    file=tmp/'steps.gz'
    with file.open('xb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',compresslevel=1,mtime=0) as f:
            def write(request,info):
                executed=info.get('executed')
                # Strict guard is accept unchanged or reject.
                constrained=request if executed is not None else None
                payload=[obs,env._d.qpos.tolist(),env._d.qvel.tolist(),request,constrained,executed,info.get('reason')]
                f.write((json.dumps(payload,separators=(',',':'),allow_nan=False)+'\n').encode())
            write(None,{})
            for n,a in enumerate(reference(c),1):
                shape(a,n,'staged-v1')
                obs,_,done,_,info=env.step(a)
                write(a.tolist(),info)
                if n%500==0:
                    capacity(raw.tell(),shutil.disk_usage(base).free,1024**2)
                    require(raw.tell()<14*1024**2,'oversize')
                if interrupt and n==17:
                    raise InterruptedError
                if done:
                    break
            else:
                raise RuntimeError("no terminal")
        raw.flush()
        os.fsync(raw.fileno())
    meta=dict(**row,id=c.seed,config_hash=sha(row),source=digest(MANIFEST),version=VERSION,
              schema=SCHEMA,controller='staged-v1',contract=HASH,attempts=n,
              instruction="Transfer cup R to D to W to O",seconds=time.perf_counter()-start,
              bytes=file.stat().st_size,hash=digest(file),terminal=info,events=env.events)
    with (tmp/'meta.json').open('x') as f:
        json.dump(meta,f,allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    tmp.rename(target)
    return meta


def audit(row,base=BASE):
    target=check(row,base)
    meta=json.loads((target/'meta.json').read_text())
    file=target/'steps.gz'
    require(meta['config_hash']==sha(row) and meta['contract']==HASH and meta['source']==C['source']
            and meta['controller']=='staged-v1' and meta['version']==VERSION and meta['schema']==SCHEMA
            and all(meta[k]==v for k,v in row.items()) and meta['id']==row['config']['seed']
            and meta['hash']==digest(file) and file.stat().st_size==meta['bytes'],target)
    tick=0
    with gzip.open(file) as stream:
        for i,line in enumerate(stream):
            obs,q,v,a,b,u,label=json.loads(line)
            s,p=obs['sensor'],obs['privileged']
            if i:
                require(len(a)==7 and all(map(math.isfinite,a)) and
                        (a==b==u or (b is u is None and label and meta['events'])),i)
                tick+=int(u is not None)
            else:
                require(a is b is u is None,i)
            require(len(q)==14 and len(v)==13 and all(map(math.isfinite,q+v)) and
                    abs(obs['time']-tick*.002)<1e-10 and math.isfinite(s['gap']) and
                    all(len(vec)==7 and all(map(math.isfinite,vec)) for vec in
                        (s['q'],s['dq'],p['tool'],p['cup'],s['target'])) and
                    all(len(pair)==2 for pair in p['contacts']) and
                    label==(meta['terminal']['reason'] if i==meta['attempts'] else None),i)
    require(i==meta['attempts'] and label and meta['terminal']['success']==(label=='PASS')
            and (label!='PASS' or tick==11160 and not meta['events']),target)
    return meta


def produce(row):
    episode(row)
    return audit(row)


def main():
    require(C==contract() and len(ROWS)==1300,'contract')
    require(json.loads((OUT/'shard.json').read_text())['writer']==digest(Path(__file__)),'unqualified writer')
    BASE.mkdir(exist_ok=True)
    with (BASE/'journal.jsonl').open('a+') as log,ProcessPoolExecutor(8) as pool:
        fcntl.flock(log,fcntl.LOCK_EX|fcntl.LOCK_NB)
        log.seek(0)
        entries=list(map(json.loads,log))
        pending=resume(C,entries,0,shutil.disk_usage(BASE).free,0)
        def record(key,stage,**kw):
            e=dict(id=key,stage=stage,contract=HASH,**kw)
            print(json.dumps(e),file=log,flush=True)
            os.fsync(log.fileno())
            entries.append(e)
        def finish(meta):
            t=meta['terminal']
            record(str(meta['id']),'terminal',payload=meta['hash'],ticks=meta['attempts'],
                   reason=t['reason'],events=meta['events'],success=t['success'])
        for key,stage in pending.items():
            target=check(ROWS[key],BASE)
            if target.exists():
                finish(audit(ROWS[key]))
            elif stage=='reserved':
                tmp=target.with_suffix('.partial')
                if tmp.exists():
                    tmp.rename(target.with_suffix(f'.interrupted{len(entries)}'))
                record(key,'interrupted')
        done={e['id'] for e in entries if e['stage']=='terminal'}
        jobs=[key for key in ROWS if key not in done]
        for offset in range(0,len(jobs),32):
            batch=jobs[offset:offset+32]
            used=sum(p.stat().st_size for p in BASE.rglob('*') if p.is_file())
            capacity(used,shutil.disk_usage(BASE).free,(len(batch)+1)*16*1024**2)
            for key in batch:
                record(key,'reserved')
            for meta in pool.map(produce,[ROWS[k] for k in batch]):
                finish(meta)
            resume(C,entries,0,shutil.disk_usage(BASE).free,0)
        data=[json.loads((check(r,BASE)/'meta.json').read_text()) for r in ROWS.values()]
        require(len({m['hash'] for m in data})==1300,'duplicates')
        tmp=BASE/'manifest.tmp'
        tmp.write_text(json.dumps(data))
        tmp.replace(BASE/'manifest.json')


if __name__=='__main__':
    main()
