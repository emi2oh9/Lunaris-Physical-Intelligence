import json,gzip,math
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pilot.run import BASE,load,sha,MANIFEST,digest,ROOT


def require(ok,where):
    if not ok:
        raise ValueError(where)


def inspect(meta):
    seed=meta['id']
    folder=BASE/meta['split']/str(seed)
    file=folder/'steps.gz'
    require(json.loads((folder/'meta.json').read_text())==meta and
            digest(file)==meta['hash'] and meta['source']==digest(MANIFEST) and
            file.stat().st_size==meta['bytes'],seed)
    tick=0
    with gzip.open(file) as stream:
        for i,line in enumerate(stream):
            obs,q,v,a,b,c,label=json.loads(line)
            terminal=i==meta['attempts']
            if i:
                require(len(a)==7 and all(map(math.isfinite,a)) and
                        (a==b==c or terminal and b is c is None and meta['events']),(seed,i))
                tick+=int(c is not None)
            else:
                require(a is b is c is None,seed)
            p,s=obs['privileged'],obs['sensor']
            require(len(q)==14 and len(v)==13 and all(map(math.isfinite,q+v)) and
                    abs(obs['time']-tick*.002)<=1e-10 and
                    (label==meta['terminal']['reason'] if terminal else label is None)
                    and all(len(t)==7 and all(map(math.isfinite,t)) for t in
                            [s['q'],s['dq'],s['target'],p['cup'],p['tool']])
                    and all(len(pair)==2 for pair in p['contacts']),(seed,i))
    require(i==meta['attempts'] and meta['terminal']['success']==(label=='PASS')
            and (not meta['terminal']['success'] or tick==11160 and not meta['events']),seed)
    return tick


def audit():
    records=json.loads((BASE/'manifest.json').read_text())
    expected=[r for r in load()['rows'] if r['pilot']]
    require(len(records)==len(expected)==100 and len({r['hash'] for r in records})==100,'duplicates')
    require({p.parent for p in BASE.glob('*/*/meta.json')}==
            {BASE/r['split']/str(r['config']['seed']) for r in expected},'folders')
    for row,meta in zip(expected,records):
        require(meta['id']==row['config']['seed'] and meta['config_hash']==sha(row)
                and all(meta[k]==v for k,v in row.items()),'config')
    with ProcessPoolExecutor(5) as pool:
        ticks=sum(pool.map(inspect,records))
    summary=dict(manifest=digest(BASE/'manifest.json'),ticks=ticks,
                 bytes=sum(r['bytes'] for r in records),worker_seconds=sum(r['seconds'] for r in records))
    for split in ['train','validation','heldout']:
        summary[split]=Counter(r['terminal']['reason'] for r in records if r['split']==split)
    print(summary)
    (ROOT/'results/pi11/audit.json').write_text(json.dumps(summary,indent=2))


if __name__=='__main__':
    audit()
