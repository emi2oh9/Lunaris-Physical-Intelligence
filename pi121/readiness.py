"""Metadata contract and synthetic recovery tests only. No trajectory writer."""
import json,shutil
from pilot.design import load,sha
from pi12.budget import VERSION,CAP,RESERVE,allocation
from pi12.lock import lock
from pi121.protocol import protocol,ROOT,digest,OUT


def contract():
    plan=protocol()
    prior=lock()
    rows=load()['rows']
    blind={r['config']['seed'] for r in prior['blind']}
    excluded={r['config']['seed'] for r in rows if r['pilot']}
    used={r['config']['seed'] for r in plan['faults']+plan['cases']}
    used.update([711001,711002,740000])
    if len(blind)!=120 or (excluded|blind)&used or len(rows)!=1400:
        raise ValueError("partition")
    ids={str(r['config']['seed']):dict(split=r['split'],group=r['group'],hash=sha(r))
         for r in rows if not r['pilot']}
    if len(ids)!=1300 or set(map(int,ids))&(blind|excluded|used):
        raise ValueError("overlap")
    return dict(version=VERSION,controller='staged-v1',hashes=plan['hashes'],source=digest(ROOT/'docs/source.json'),
                strict_m_s=.06,budget=allocation(),cap=CAP,reserve=RESERVE,eligible=ids)


def resume(contract,entries,used,free,need):
    """Validate an ordered journal and identify open reservations eligible for recovery."""
    if min(used,free,need)<0 or used+need>CAP or free-need<RESERVE:
        raise ValueError('capacity')
    state={}
    payloads=set()
    version=sha(contract)
    for e in entries:
        key=e['id']
        stage=e['stage']
        if key not in contract['eligible'] or e['contract']!=version:
            raise ValueError('provenance')
        before=state.get(key)
        if (before,stage) not in {(None,'reserved'),('reserved','interrupted'),
                                   ('interrupted','reserved'),('reserved','terminal')}:
            raise ValueError('duplicate or invalid transition')
        if stage=='terminal':
            if e['payload'] in payloads or not e['reason'] or e['success']!=(
                    e['reason']=='PASS' and e['ticks']==11160 and not e['events']):
                raise ValueError('payload or outcome')
            payloads.add(e['payload'])
        state[key]=stage
    return {k:v for k,v in state.items() if v!='terminal'}


if __name__=='__main__':
    c=contract()
    resume(c,[],0,shutil.disk_usage(ROOT).free,CAP)
    with (OUT/'contract.json').open('x') as f:
        json.dump(c,f,indent=1)
