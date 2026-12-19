"""Retrospective arithmetic audit only. No stepping, fitting or controller selection."""
import json,gzip
import numpy as np
from benchmark222.freeze import OUT,KEY,MODEL,check,digest
from simulation.controller import ik
from recovery.env import Skills,mj
from recovery.policy import Policy
from pi12.lock import lock


def verify_actions():
    check()
    policy=Policy(KEY,MODEL)
    errors=np.zeros(3)
    count=0
    cases={c['config']['seed']:c['config'] for c in lock()['blind']}
    for line in (OUT/'blind/ledger.jsonl').read_text().splitlines():
        row=json.loads(line)
        if row['name']!='neural':continue
        path=OUT/'blind'/row['trace']
        assert digest(path)==row['sha256']
        with gzip.open(path) as f:trace=json.load(f)
        e=Skills(cases[row['seed']],7)
        e._d=mj.MjData(e._m)
        e._d.qpos[:]=row['initial']
        mj.mj_forward(e._m,e._d)
        tcp=e.tcp()
        prev=e._d.qpos[:7].copy()
        target=np.array([*e.site['R'],120.,23.])
        vel=np.zeros(4)
        limit=np.array([.09,.09,.09,.025])
        x=np.zeros(17)
        frac=np.arange(1,6)[:,None]/5
        assert len(trace)==row['calls']
        for i,r in enumerate(trace):
            assert abs(r['t']-i*.01)<1e-9 and r['ticks']==5*(i+1)
            x[:3]=.6*np.asarray(tcp)+.4*target[:3]
            x[3]=.6*target[3]+.4*target[3]
            x[4:8]=r['goal']
            raw=policy(x)
            vel+=np.clip(np.clip(r['raw'],-1,1)*[.62,.62,.62,.145]-vel,-limit,limit)
            target+=vel
            q=ik(*target)
            commands=prev+(q-prev)*frac
            commands[:,0]+=row['pan_residual']*frac[:,0]
            errors=np.maximum(errors,[abs(raw-r['raw']).max(),abs(q-r['parameterized']).max(),
                                      abs(commands-r['executed']).max()])
            prev=commands[-1]
            tcp=r['tcp']
            count+=1
    assert count==251058 and np.all(errors<1e-10),errors
    print(count,errors)


if __name__=='__main__':verify_actions()
