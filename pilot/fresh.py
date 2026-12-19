import json
import numpy as np
import mujoco as mj
from concurrent.futures import ProcessPoolExecutor
from pilot.design import load
from qualification.controlled import Scenario, Controlled, reference
from qualification.guard import Monitor
from qualification.replay import retention,OUT
from safety.guard import Stop,command,check
from environments.transfer import STATIONS
from simulation.controller import path


def test_case(args):
    row,mode=args
    c=Scenario(**row['config'])
    env=Controlled(c)
    env.reset()
    m,d=env._m,env._d
    monitor=Monitor()
    peak=0.
    crossings=[]
    changes=[]
    last=None
    retained=0
    metrics=None
    intervention=None
    for j,a in enumerate(reference(c),1):
        phase=path[j-1][0]
        try:
            d.ctrl[:]=command(a,env._previous,m)
            mj.mj_step(m,d)
            v=d.qvel[5:7]
            peak=max(peak,float(max(abs(v))))
            if max(abs(v))>.06:
                crossings.append([j,*v.tolist()])
            pairs=sorted(set(map(tuple,d.contact.geom.tolist())))
            if pairs!=last:
                changes.append([j,pairs])
                last=pairs
            poses=env._poses()
            if mode=='strict':
                check(m,d,poses,STATIONS[phase])
                retention(d,m,phase)
            else:
                monitor.check(m,d,poses,STATIONS[phase],phase,env._previous,j)
            retained+=int(phase in (4,16,24))
            metrics=next(env._score)
            env._previous=a
        except Stop as exc:
            intervention=str(exc)
            break
    if metrics and (c.ox or c.oy):
        import math
        metrics["O_mm"]=math.dist((1000*d.body("cup").xpos).round(5),
                                  [57.9+c.ox,-168.1+c.oy,50])
        failures=[x for x in metrics["classification"].split("|") if x not in ("PASS","error")]
        if any(metrics[k+"_mm"]>2 for k in "DWO"):
            failures.append("error")
        metrics["classification"]="|".join(failures) or "PASS"
    return dict(**row,mode=mode,attempt=j,duration=d.time,peak=peak,crossings=crossings,
                accepted_transients=monitor.transients,contact_changes=changes,
                retained_ticks=retained,metrics=metrics,stop=intervention,
                outcome=intervention or metrics['classification'])


if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=list(pool.map(test_case,[(r,m) for r in load()['fresh'] for m in ('strict','experimental')]))
    (OUT/'pi11/safety.json').write_text(json.dumps(rows,allow_nan=False))
