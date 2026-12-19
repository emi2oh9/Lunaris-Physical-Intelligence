"""Test harness only. Alter data at the specified interface, never the safety decision."""
import json
from unittest.mock import patch
import numpy as np
import mujoco as mj
from pi121.protocol import OUT,protocol
from qualification.controlled import Controlled,Scenario,reference
from pi12.control import path,shape


def snapshot(d):
    return (d.time,d.ctrl.tobytes(),d.qpos.tobytes(),d.qvel.tobytes())


def run(f):
    c=Scenario(**f['config'])
    env=Controlled(c)
    env.reset()
    m,d=env._m,env._d
    ident=f['id']
    kind=f['kind']
    value=f['value']
    tick=f['tick']
    integrated=mj.mj_step
    observe=env._observe
    evidence={}
    actions=[]
    branch=mj.MjData(m)
    detected=None
    occurred=False

    def physics(model,data):
        if ident=='clearance':
            mj.mj_copyData(branch,m,d)
            integrated(m,branch)
        if kind=='before_step':
            d.qpos[7:10]=value
            d.qvel[7:]=0
            if f.get('unloaded'):
                d.qpos[5:7]=.014
                d.qvel[5:7]=0
        integrated(m,d)
        if ident.startswith('jaw'):
            d.qvel[5]=value
        elif ident=='joint':
            d.qvel[0]=value
        elif ident=='position':
            d.qpos[0]=value
        elif ident=='workspace':
            d.qpos[7]=value
        evidence.update(q=d.qpos.tolist(),dq=d.qvel.tolist(),phase=path[tick-1][0],
                        contacts=[[m.geom(a).name,m.geom(b).name,float(pt.dist)]
                                  for pt,(a,b) in zip(d.contact,d.contact.geom)])
        if ident=='clearance':
            a,b=m.geom('bottom').id,m.geom(f.get('surface','floorA')).id
            evidence.update(distance_mm=1000*mj.mj_geomDistance(m,d,a,b,.06,None),
                            geometric_mm=1000*(d.geom_xpos[a,2]-m.geom_size[a,1]
                                              -d.geom_xpos[b,2]-m.geom_size[b,1 if f.get("surface")=="W" else 2]))

    def sensor(poses):
        obs=observe(poses)
        if ident=='stale':
            obs['time']+=value
            evidence['age']=d.time-obs['time']
        if ident=='bad_sensor':
            obs['sensor']['q'][0]=float(value)
            evidence['encoder']=str(obs['sensor']['q'][0])
        return obs

    for j,a in enumerate(reference(c),1):
        shape(a,j,'staged-v1')
        if j==tick:
            previous=snapshot(d)
            if kind=='command':
                a[0]=a[0]+value if ident=='slew' else float(value)
                evidence.update(delta=str(a[0]-env._previous[0]),pan=str(a[0]))
            with patch.object(mj,'mj_step',physics),patch.object(env,'_observe',sensor):
                obs,reward,done,_,info=env.step(a)
            if ident=='clearance':
                mins=env._score.gi_frame.f_locals['mins']
                evidence['sample']=[v for v in mins.values() if v[3]==j-1 and v[0]<5]
                if evidence['sample']:
                    detected=j
                mj.mj_copyData(d,m,branch)
            if kind=='command':
                evidence['unchanged']=snapshot(d)==previous
        else:
            obs,reward,done,_,info=env.step(a)
        if j>=tick:
            actions.append(dict(tick=j,requested=[float(x) if np.isfinite(x) else str(x) for x in a],
                                executed=info['executed'],ctrl=d.ctrl.tolist()))
        if done or (j>=tick and ident!='clearance'):
            break
    occurred=witness(ident,evidence)
    first=tick-int(kind=='command')
    expected=11160 if ident=='clearance' else first
    actual=env._index if done else None
    reason=info['reason']
    matched=reason==f['expected']
    if ident!='clearance' and matched:
        detected=actual
    refused=[]
    if done:
        state=snapshot(d)
        for _ in range(2):
            try:
                env.step(a)
                refused.append(False)
            except RuntimeError:
                refused.append(snapshot(d)==state)
    blocked=refused==[True,True]
    response=(blocked and actual==expected and detected==first and reward==0 and not info['success']
              and (kind!='command' or evidence.get('unchanged') and info['executed'] is None))
    status=('INVALID' if not occurred else 'MISS' if not matched or detected is None
            else 'RESPONSE' if not response else 'PASS')
    injected=first-int(kind=='before_step')
    times=dict(injection=injected,detectable=first,detection=detected,termination=actual)
    return dict(**f,status=status,witness=evidence,observed=ident if occurred else None,
                reason=reason,ticks=times,seconds={k:v*.002 if v is not None else None for k,v in times.items()},
                detection_latency=None if detected is None else detected-first,
                termination_latency=None if actual is None else actual-first,
                refused=refused,actions=actions,events=env.events,terminal=info)


def witness(name,e):
    if not e:
        return False
    if name in ('nan','infinity'):
        return not np.isfinite(float(e['pan']))
    if name=='slew':
        return abs(float(e['delta']))>.003 and abs(float(e['pan']))<=1.91986
    if name=='range':
        return float(e['pan'])>1.91986
    if name.startswith('jaw'):
        return abs(e['dq'][5])>.06
    if name=='joint':
        return abs(e['dq'][0])>1.5
    if name=='position':
        return e['q'][0]>1.91986
    if name=='workspace':
        return e['q'][7]>.24
    if name=='contact':
        return any({a,b}=={'bottom','W'} and dist<0 for a,b,dist in e['contacts'])
    if name=='loss':
        return e['phase']==4 and not any('Pad' in a+b for a,b,_ in e['contacts'])
    if name=='clearance':
        return 0<e['distance_mm']<5 and 0<e['geometric_mm']<5
    if name=='stale':
        return e['age']>.001
    return not np.isfinite(float(e['encoder']))


if __name__=='__main__':
    with (OUT/'faults.jsonl').open('x') as stream:
        for f in protocol()['faults']:
            row=run(f)
            print(json.dumps(row,allow_nan=False),file=stream,flush=True)
            print(row['id'],row['status'],row['reason'],row['witness'].get('sample'))
