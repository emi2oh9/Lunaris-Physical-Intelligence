import json,gzip,time,os
from concurrent.futures import ProcessPoolExecutor
from simulation.source import ROOT,digest,MANIFEST
from qualification.controlled import Scenario,Controlled,reference
from pilot.design import load,sha

BASE=ROOT/'datasets/pi11'


def episode(row,base=BASE):
    c=Scenario(**row['config'])
    folder=base/row['split']
    folder.mkdir(exist_ok=True,parents=True)
    target=folder/str(c.seed)
    if target.exists():
        meta=json.loads((target/'meta.json').read_text())
        if meta['config_hash']!=sha(row) or digest(target/'steps.gz')!=meta['hash']:
            raise ValueError("duplicate or corrupt")
        return meta
    tmp=folder/f'.{c.seed}.partial'
    tmp.mkdir(exist_ok=True)
    start=time.perf_counter()
    env=Controlled(c)
    obs,_=env.reset()
    file=tmp/'steps.gz'
    with file.open('wb') as raw,gzip.GzipFile(filename='',fileobj=raw,mode='wb',compresslevel=1,mtime=0) as f:
        def write(request,info):
            executed=info.get('executed')
            payload=[obs,env._d.qpos.tolist(),env._d.qvel.tolist(),request,executed,executed,info.get('reason')]
            f.write((json.dumps(payload,separators=(',',':'),allow_nan=False)+'\n').encode())
        write(None,{})
        for n,a in enumerate(reference(c),1):
            obs,_,done,_,info=env.step(a)
            write(a.tolist(),info)
            if done:
                break
        else:
            raise RuntimeError("no terminal")
    meta=dict(**row,id=c.seed,config_hash=sha(row),source=digest(MANIFEST),version=1,
              instruction="Transfer cup R to D to W to O",controller="PI02-reference-strict",
              attempts=n,seconds=time.perf_counter()-start,bytes=file.stat().st_size,
              hash=digest(file),terminal=info,events=env.events)
    (tmp/'meta.json').write_text(json.dumps(meta,allow_nan=False))
    tmp.rename(target)
    return meta


if __name__=='__main__':
    rows=[r for r in load()['rows'] if r['pilot']]
    with ProcessPoolExecutor(6) as pool:
        data=list(pool.map(episode,rows))
    tmp=BASE/'manifest.tmp'
    tmp.write_text(json.dumps(data,indent=1))
    tmp.replace(BASE/'manifest.json')
