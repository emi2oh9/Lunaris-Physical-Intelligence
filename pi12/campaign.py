"""Second, enforced campaign. Never advance after the first rejected step."""
import json
from concurrent.futures import ProcessPoolExecutor
from collections import deque
import mujoco as mj
from environments.transfer import Transfer, STATIONS
from evaluation.score import score
from simulation.adapter import initial
from simulation.controller import path
from simulation.source import verify
from safety.guard import command, Stop
from qualification.guard import Monitor
from qualification.model import build, schedule
from qualification.replay import OUT, estimate, compare, LIMITS
from qualification.schema import validate


def run(case):
    i,kind,g,mu,pan,lag,seed,od,bias,enabled = case
    offset = (pan-estimate(seed,pan,bias,enabled))/1000
    env = Transfer.__new__(Transfer)
    env._m = m = build(g,mu,od)
    env._d = d = initial(m,seed)
    env._pose_data = mj.MjData(m)
    previous = d.qpos[:7].copy()
    peak=0.
    start=time.perf_counter()
    check(m,d,env._poses(),"R")
    scorer = score(m,d)
    next(scorer)
    history = deque(maxlen=lag+1)
    result = dict(id=i,mode="staged-v1",interventions=[],success=False)
    for j,(phase,q) in enumerate(path,1):
        a = shape(q.copy(),j,"staged-v1")
        a[0] += offset
        history.append(d.qpos[:5].copy())
        if lag:
            a[:5] += .25*(q[:5]-history[0])
        try:
            d.ctrl[:] = command(a,previous,m)
            mj.mj_step(m,d)
            env._index = j
            poses = env._poses()
            peak=max(peak,*abs(d.qvel[5:7]))
            check(m,d,poses,STATIONS[phase])
            retention(d,m,phase)
            validate(env._observe(poses),a,j,LIMITS,m.ngeom)
        except Stop as exc:
            result["interventions"].append(dict(attempt=j,time=d.time,reason=str(exc)))
            result.update(peak=peak,duration=d.time,seconds=time.perf_counter()-start)
            return result
        previous = a
        metrics = next(scorer)
    result.update(peak=peak,duration=d.time,seconds=time.perf_counter()-start,metrics=metrics,success=metrics["classification"]=="PASS")
    return result


import time
from pi12.control import shape
from pi12.lock import lock
from pi12.trial import run as fresh
from safety.guard import check
from qualification.replay import retention

if __name__=='__main__':
    verify()
    data=lock()
    with ProcessPoolExecutor(7) as pool:
        for name,func,jobs in [('archive',run,data['archive']),
                               ('fresh',fresh,[(r,m) for r in data['campaign'] for m in data['modes']])]:
            file=OUT/'pi12'/f'{name}.jsonl'
            completed=len(file.read_text().splitlines()) if file.exists() else 0
            with file.open('a') as stream:
                for row in pool.map(func,jobs[completed:]):
                    print(json.dumps(row,allow_nan=False),file=stream,flush=True)
