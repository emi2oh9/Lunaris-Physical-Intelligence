import json
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from pi121.protocol import protocol,OUT
from qualification.controlled import Controlled,Scenario,reference
from pi12.control import shape,path


def run(row):
    c=Scenario(**row['config'])
    env=Controlled(c)
    env.reset()
    slip={}
    starts={}
    contacts=both=0
    speed=0.
    for j,a in enumerate(reference(c),1):
        obs,_,done,_,info=env.step(shape(a,j,'staged-v1'))
        d=env._d
        speed=max(speed,*abs(d.qvel[5:7]))
        contacts+=d.ncon
        phase=path[j-1][0]
        if phase in (4,16,24):
            pairs=obs['privileged']['contacts']
            names={env._m.geom(x).name for p in pairs for x in p}
            both+=int({'leftPad','rightPad'}<=names)
            tool=d.body('gripper')
            local=tool.xmat.reshape(3,3).T@(d.body('cup').xpos-tool.xpos)
            distance=float(1000*np.linalg.norm(local-starts.setdefault(phase,local)))
            slip[phase]=max(distance,slip.get(phase,0))
        if done:
            break
    return dict(**row,steps=j,terminal=info,events=env.events,peak=speed,slip_mm=slip,
                contact_points=contacts,bilateral_ticks=both)


if __name__=='__main__':
    with ProcessPoolExecutor(5) as pool,(OUT/'cases.jsonl').open('x') as f:
        for row in pool.map(run,protocol()['cases']):
            print(json.dumps(row,allow_nan=False),file=f,flush=True)
