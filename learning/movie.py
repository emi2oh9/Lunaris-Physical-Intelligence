"""Offline schematic replay built from actual validation qpos, including terminal states."""
from learning.rollout import OUT,load,Controlled,Scenario,gzip,json
from simulation.controller import stations
import mujoco as mj
from pathlib import Path

c=next(r['config'] for r in load()['rows'] if r['config']['seed']==200175)
env=Controlled(Scenario(**c))
env.reset()
m,d=env._m,env._d
rows=list(map(json.loads,(OUT/'development.jsonl').read_text().splitlines()))


def xyz(v):
    return [round(float(a)*1000,3) for a in v]


def trace(model):
    name=model+'-200175-0'
    r=next(x for x in rows if x['name']==name)
    frames=json.load(gzip.open(OUT/(name+'.gz')))
    result=[]
    for i,f in enumerate(frames):
        if i%2 and i!=len(frames)-1:
            continue
        d.qpos[:]=f['q']
        mj.mj_forward(m,d)
        joints=[xyz(d.body(j).xpos) for j in range(1,7)]
        pads=[xyz(d.geom(s+'Pad').xpos) for s in ['left','right']]
        cup=xyz(d.body('cup').xpos)
        result.append([round(f['t'],4),joints,pads,cup,[round(x,6) for x in f['goal']],f['both'],f['contacts']])
    return dict(frames=result,reason=r['terminal']['reason'],success=r['terminal']['success'])


data=dict(expert=trace('expert'),history=trace('history'),stations={k:xyz(m.geom(k).pos) for k in stations})
html=Path(__file__).with_name('replay.html').read_text().replace('__REPLAY__',json.dumps(data,separators=(',',':')))
(OUT/'replay.html').write_text(html)
