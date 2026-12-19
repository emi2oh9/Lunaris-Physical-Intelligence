import subprocess
from pathlib import Path
import json,gzip,time,sys
from concurrent.futures import ProcessPoolExecutor
from recovery.design import OUT,DATA,MODEL,locked
from recovery.env import *
from qualification.controlled import Scenario
from simulation.source import verify


def trial(args):
    group,skill,c,controller,tag=args
    env=Skills(c,skill)
    env.reset()
    samples=[]
    learner=None
    if controller not in ('expert','hold'):
        child=subprocess.Popen([sys.executable,'-I','-B',str(Path(__file__).with_name('worker.py')),controller],
                               stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,cwd='/')
        def learner(x):
            print(json.dumps(x.tolist()),file=child.stdin,flush=True)
            return np.asarray(json.loads(child.stdout.readline()))
    def predict(x):
        raw=learner(x) if learner else corrective(x) if controller=='expert' else np.zeros(4)
        label=corrective(x) if group in ('dagger','pilot') else None
        samples.append(dict(x=x.tolist(),network=raw.tolist(),expert=None if label is None else label.tolist(),
                            assisted=False,frame=len(env.trace)))
        return raw
    start=time.perf_counter()
    try:
        execute(env,predict)
        reason='PASS'
    except Stop as exc:
        reason=str(exc)
    if learner:
        child.stdin.close()
        if child.wait()!=0:raise RuntimeError('worker failed')
    env._done=True
    prior=env._d.time
    try: env.advance(env.prev,False)
    except RuntimeError: pass
    else: raise AssertionError('step after termination')
    assert prior==env._d.time
    result=dict(seed=c['seed'],skill=skill,controller=controller,group=group,tag=tag,
        reason=reason,ticks=env.ticks,setup=getattr(env,'setup_ticks',0),decisions=len(samples),
        seconds=time.perf_counter()-start,errors=env.errors,peak=env.peak,tilt=env.tilt,
        clearance=env.clearance,carry=env.carry_ticks,post_stop_blocked=True,
        last_tcp=env.tcp().tolist(),last_cup=env.cup().tolist(),last_goal=env.goal.tolist())
    folder=DATA if group in ('dagger','pilot') else OUT
    name=f'{tag}-{c["seed"]}.gz'
    with gzip.open(folder/name,'xt',compresslevel=1) as stream:
        json.dump(dict(summary=result,config=c,samples=samples,trace=env.trace),stream,allow_nan=False)
    return result


def batch(group,skill,controller,tag=None,count=None):
    verify()
    tag=tag or f'{group}-{skill}-{controller}'
    rows=locked()[group][str(skill)][:count]
    with ProcessPoolExecutor(6) as pool,(OUT/(tag+'.jsonl')).open('x') as f:
        results=[]
        for r in pool.map(trial,[(group,skill,c,controller,tag) for c in rows]):
            print(json.dumps(r),file=f,flush=True)
            results.append(r)
    from collections import Counter
    print(tag,Counter(r['reason'] for r in results),flush=True)
    return results


if __name__=='__main__':
    batch(sys.argv[1],int(sys.argv[2]),sys.argv[3])
