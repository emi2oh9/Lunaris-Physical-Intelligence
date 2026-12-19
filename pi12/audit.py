"""Compare complete result sets without tuning the frozen controller."""
import json
from collections import Counter
from statistics import mean
from pi12.lock import lock, ROOT

OUT=ROOT/'results/pi12'


def read(file):
    return [json.loads(l) for l in file.read_text().splitlines()]


def require(test,reason):
    if not test:
        raise ValueError(reason)


def stats(rows):
    good=[r for r in rows if r['outcome']=='PASS']
    for r in good:
        m=r['metrics']
        require(not r['stop'] and abs(r['duration']-22.32)<1e-10 and
                all(m[s+'_seated'] and m[s+'_mm']<=2 for s in 'DWO') and
                not (m['unexpected_points'] or m['clearance_flags'] or m['limit_steps'] or m['tilt_steps'])
                and m['min_pad_N']>0 and all(m[f'carry{k}']==750 for k in (4,16,24)),'invalid pass')
        if r['mode']!='experimental':
            require(r['peak']<=.06,'strict violation')
    return dict(outcomes=Counter(r['outcome'] for r in rows),mean_seconds=mean(r['seconds'] for r in rows),
                passed_peak=max((r['peak'] for r in good),default=None),
                worst_mm=max((r['metrics'][s+'_mm'] for r in good for s in 'DWO'),default=None))


def audit():
    data=lock()
    archive=read(OUT/'archive.jsonl')
    old=read(ROOT/'results/ledger.jsonl')
    fresh=read(OUT/'fresh.jsonl')
    require(len(archive)==len(old)==206 and len(fresh)==204,'incomplete')
    regressions=[]
    comparisons=[]
    for i,(a,b) in enumerate(zip(archive,old),1):
        require(a['id']==b['archived']['id']==i and b['scenario']==data['archive'][i-1],'archive order')
        a['stop']=a['interventions'][0]['reason'] if a['interventions'] else None
        a['outcome']=a['stop'] or a['metrics']['classification']
        if a['success']!=(b['archived']['classification']=='PASS'):
            regressions.append(i)
        comparisons.append(dict(id=i,group=b['group'],original=b['archived']['classification'],
                                staged=a['outcome'],delta_mm={s:a['metrics'][s+'_mm']-b['archived'][s+'_mm']
                                for s in 'DWO'} if 'metrics' in a else None))
    summary=dict(archive=stats(archive),regressions=regressions,
                 development={m:stats([r for r in json.loads((OUT/'development.json').read_text()) if r['mode']==m])
                              for m in ['strict','ramp240','ramp300','stage','kv12','staged-v1']})
    summary['archive_groups']={g:stats([a for a,b in zip(archive,old) if b['group']==g])
                               for g in sorted(set(r['group'] for r in old))}
    recoveries=[]
    for i,scenario in enumerate(data['campaign']):
        a,b,c=fresh[3*i:3*i+3]
        for r,mode in zip((a,b,c),data['modes']):
            require(r['config']==scenario['config'] and r['group']==scenario['group'] and r['mode']==mode,'order')
        seed=a['config']['seed']
        if a['group'] in ('negative','stress'):
            if c['outcome']=='PASS':
                regressions.append(seed)
        elif c['outcome']!='PASS' and (a['group']!='discovery' or a['outcome']=='PASS'):
            regressions.append(seed)
        if (a['stop']=='velocity' and b['outcome']=='PASS' and 0<len(b['accepted_transients'])<=2
                and all(abs(v)<=.08 for t in b['accepted_transients'] for v in t['velocity'])
                and a['group'] not in ('negative','stress')):
            recoveries.append(seed)
    summary.update(recoveries=recoveries,path_A=not regressions)
    summary['fresh']={g:{m:stats([r for r in fresh if r['group']==g and r['mode']==m])
                      for m in data['modes']} for g in sorted(set(r['group'] for r in fresh))}
    return summary,comparisons


if __name__=='__main__':
    summary,comparisons=audit()
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2))
    (OUT/'comparison.json').write_text(json.dumps(comparisons,indent=2))
    print(summary['archive'],summary['regressions'],summary['recoveries'])
    for k,v in summary['fresh'].items():
        print(k,[x['outcomes'] for x in v.values()])
