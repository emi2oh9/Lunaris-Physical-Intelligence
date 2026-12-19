import gzip,json,math
from collections import Counter
from recovery.design import DATA,OUT,MODEL,locked
from simulation.source import digest
import numpy as np


def rows(file):
    return [json.loads(x) for x in file.read_text().splitlines()]


def interval(k,n):
    z=1.959964
    p=k/n
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [(p+z*z/(2*n)+s*h)/(1+z*z/n) for s in (-1,1)]


def summarize():
    plan=locked()
    counts=Counter()
    stats={}
    manifest=[]
    for f in sorted(OUT.glob('*.jsonl')):
        group=f.name.split('-')[0]
        if group not in plan:continue
        records=rows(f)
        if not records:continue
        k=records[0]['skill']
        reasons=Counter(r['reason'] for r in records)
        counts[group]+=len(records)
        folder=DATA if group in ('dagger','pilot') else OUT
        for i,r in enumerate(records):
            assert r['seed']==plan[group][str(k)][i]['seed'] and r['post_stop_blocked']
            file=folder/f"{r['tag']}-{r['seed']}.gz"
            assert file.is_file()
            if folder==DATA:
                item=json.load(gzip.open(file))
                assert item['summary']==r and item['config']==plan[group][str(k)][i]
                assert all(s['expert'] is not None for s in item['samples'])
                manifest.append(dict(file=file.name,sha256=digest(file),**r))
        stats[f.stem]=dict(outcomes=reasons,n=len(records),ci=interval(reasons['PASS'],len(records)),
                         decisions=sum(r['decisions'] for r in records),max_speed=max(r['peak'] for r in records),
                         min_clearance=min(r['clearance'] for r in records),peak_tilt=max(r['tilt'] for r in records),
                         max_mm=max([e for r in records for e in r['errors'].values()] or [None]),
                         seconds=float(np.mean([r['ticks']*.002 for r in records])))
    (DATA/'manifest.json').write_text(json.dumps(dict(version='corrective-v1',rows=manifest),indent=1))
    result=dict(counts=counts,stats=stats)
    (OUT/'summary.json').write_text(json.dumps(result,indent=1))
    print(counts)
    for key,v in stats.items():
        if key.startswith('dev') and 'goal' in key:print(key,v)


if __name__=='__main__':summarize()
