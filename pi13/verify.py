"""Reconcile every audited episode with the durable journal, contract and manifest."""
from collections import Counter
from pi13.writer import *


def verify_release():
    require(contract()==C,'source')
    journal=list(map(json.loads,(BASE/'journal.jsonl').read_text().splitlines()))
    used=sum(f.stat().st_size for f in BASE.rglob('*') if f.is_file())
    require(not resume(C,journal,used,shutil.disk_usage(BASE).free,0),'open reservations')
    closed={e['id']:e for e in journal if e['stage']=='terminal'}
    manifest=BASE/'manifest.json'
    records=json.loads(manifest.read_text())
    require(len(closed)==len(records)==len(ROWS)==1300,'count')
    require(set(closed)==set(ROWS)=={str(r['id']) for r in records},'membership')
    require({p.parent for p in BASE.glob('*/*/meta.json')}=={check(r,BASE) for r in ROWS.values()},'directories')
    summary=dict(version=VERSION,manifest=digest(manifest),used=used,contract=HASH,
                 worker_seconds=sum(x['seconds'] for x in records),
                 recorded_steps=sum(x['attempts'] for x in records),
                 restarts=sum(e['stage']=='interrupted' for e in journal),
                 splits={},failed=[])
    for r in records:
        key=str(r['id'])
        row=ROWS[key]
        target=check(row,BASE)
        t=r['terminal']
        require(json.loads((target/'meta.json').read_text())==r and
                closed[key]['payload']==r['hash']==digest(target/'steps.gz') and
                closed[key]['reason']==t['reason'] and closed[key]['success']==t['success'] and
                closed[key]['events']==r['events'] and closed[key]['ticks']==r['attempts'] and
                sha(row)==r['config_hash'] and r['contract']==HASH and r['schema']==SCHEMA and
                all(r[k]==v for k,v in row.items()),key)
        if t['success']:
            m=t['metrics']
            require(not (m['unexpected_points'] or m['clearance_flags'] or m['limit_steps'] or m['tilt_steps'])
                    and all(m[s+'_seated'] and m[s+'_mm']<=2 for s in 'DWO')
                    and all(m[f'carry{i}']==750 for i in (4,16,24)),key)
        else:
            summary['failed'].append(dict(id=key,step=r['attempts'],reason=t['reason']))
    for split,count in C['budget'].items():
        group=[r for r in records if r['split']==split]
        success=[r for r in group if r['terminal']['success']]
        require(len(group)==count and len(success)>=.8*count,split)
        require(len({r['group'] for r in success})>=.9*len({r['group'] for r in group}),'diversity')
        summary['splits'][split]=dict(outcomes=Counter(r['terminal']['reason'] for r in group),
            groups=len({r['group'] for r in success}),
            ranges={k:[min(r['config'][k] for r in success),max(r['config'][k] for r in success)]
                    for k in success[0]['config']})
    return summary


if __name__=='__main__':
    result=verify_release()
    (OUT/'audit.json').write_text(json.dumps(result,indent=2))
    print({k:v['outcomes'] for k,v in result['splits'].items()},result['used'])
