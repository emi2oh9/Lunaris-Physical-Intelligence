import sys,subprocess,time,json,gzip,math
import numpy as np
from learning.restrict import ROOT,LIB,profile
from learning.features import project
from qualification.controlled import Scenario,Controlled,reference
from pi12.control import shape
from pilot.design import load
from pilot.views import ramp

OUT=ROOT/'results/pi22'


def worker(robust=False):
    policy=profile('infer').replace(str(ROOT/'results/pi21/train'),str(ROOT/'models/Lunaris-PI-v0.1-S'))
    code=f"import sys;sys.path.insert(0,{str(LIB)!r});exec(compile(open({str(ROOT/'learning/infer.py')!r}).read(),{str(ROOT/'learning/infer.py')!r},'exec'))"
    code=f"__file__={str(ROOT/'learning/infer.py')!r};"+code
    if robust:
        code=code.replace("learning/infer.py","learning/robust.py")
    return subprocess.Popen(['/usr/bin/sandbox-exec','-p',policy,'/usr/bin/python3','-I','-B','-c',code],
        cwd='/',stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,env={'PATH':'/usr/bin:/bin','HOME':'/var/empty'})


def ask(proc,data):
    print(json.dumps(data),file=proc.stdin,flush=True)
    return json.loads(proc.stdout.readline())


def run(proc,key,c,perturb,robust=False):
    env=Controlled(Scenario(**c))
    obs,_=env.reset()
    prev=env._previous.copy()
    if key=='expert':
        refs=reference(env._c)
    elif key in ('mean','linear','sequence'):
        s=dict(np.load(ROOT/'results/pi21/train/stats.npz'))
    else:
        ask(proc,dict(key=key,reset=prev.tolist()) if robust else key)
    timings=[]
    frames=[]
    peak=0.
    ever=False
    carry=0
    disturbance=False
    for j in range(11160):
        if perturb and j==400:
            env._d.qpos[8]+=.0002
            disturbance=True
        if key=='expert':
            a=shape(next(refs),j+1,'staged-v1')
            goal=a
        else:
            if j%5==0:
                x=project(obs,c)
                start=time.perf_counter_ns()
                if key=='mean':
                    goal=prev+s['constant']
                elif key=='linear':
                    goal=prev+np.r_[x,1.]@s['linear']
                elif key=='sequence':
                    goal=s['sequence'][j//5]
                else:
                    goal=np.array(ask(proc,x.tolist()))
                timings.append((time.perf_counter_ns()-start)/1e6)
                commands=ramp(prev,goal)
            a=commands[j%5]
        obs,_,done,_,info=env.step(a)
        prev=a
        d,m=env._d,env._m
        peak=max(peak,*abs(d.qvel[5:7]))
        names={m.geom(x).name for p in obs['privileged']['contacts'] for x in p}
        both={'leftPad','rightPad'}<=names
        ever|=both
        carry+=int(both and d.qpos[9]>.08)
        if j%5==4 or done or j==0:
            frames.append(dict(t=d.time,q=d.qpos.tolist(),goal=goal.tolist(),action=a.tolist(),
                executed=info['executed'],contacts=sorted(names),both=both))
        if done: break
    blocked=False
    try: env.step(a)
    except RuntimeError: blocked=True
    if not blocked: raise RuntimeError('unsafe')
    name=f"{key}-{c['seed']}-{int(perturb)}"
    if robust: name+='-robust'
    with gzip.open(OUT/(name+'.gz'),'wt') as f:
        json.dump(frames,f,allow_nan=False)
    return dict(name=name,model=key,seed=c['seed'],perturb=perturb,applied=disturbance,
                steps=j+1,seconds=d.time,grasp=ever,raised_ticks=carry,peak=peak,
                latency_ms=np.percentile(timings,[50,95,100]).tolist() if timings else None,
                blocked=blocked,events=env.events,terminal=info,requested=a.tolist(),
                final_cup=d.qpos[7:10].tolist())


if __name__=='__main__':
    rows=[r for r in load()['rows'] if r['split']=='validation' and not r['pilot']]
    proc=worker()
    try:
        with (OUT/'development.jsonl').open('x') as f:
            for key in ('state','history','window','mean','linear','sequence','expert'):
                for i in (0,40,80,120,160,1):
                    r=run(proc,key,rows[i]['config'],i==1)
                    print(json.dumps(r),file=f,flush=True)
                    print(r['name'],r['steps'],r['terminal']['reason'],flush=True)
    finally:
        proc.stdin.close()
        proc.wait()
