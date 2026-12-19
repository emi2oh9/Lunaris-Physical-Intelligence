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
    monitor = Monitor()
    monitor.check(m,d,env._poses(),"R",0,previous,0)
    scorer = score(m,d)
    next(scorer)
    history = deque(maxlen=lag+1)
    result = dict(id=i,transients=monitor.transients,interventions=[],success=False)
    for j,(phase,q) in enumerate(path,1):
        a = q.copy()
        a[0] += offset
        history.append(d.qpos[:5].copy())
        if lag:
            a[:5] += .25*(q[:5]-history[0])
        try:
            d.ctrl[:] = command(a,previous,m)
            mj.mj_step(m,d)
            env._index = j
            poses = env._poses()
            monitor.check(m,d,poses,STATIONS[phase],phase,previous,j)
            validate(env._observe(poses),a,j,LIMITS,m.ngeom)
        except Stop as exc:
            result["interventions"].append(dict(attempt=j,time=d.time,reason=str(exc)))
            return result
        previous = a
        metrics = next(scorer)
    result.update(metrics=metrics,success=metrics["classification"]=="PASS")
    return result


if __name__=="__main__":
    verify()
    with ProcessPoolExecutor(6) as pool, (OUT/"guarded.jsonl").open("w") as f:
        for r in pool.map(run,schedule()):
            print(json.dumps(r,allow_nan=False),file=f,flush=True)
            if not r["success"]:
                print(r,flush=True)
