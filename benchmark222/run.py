from collections import deque
from concurrent.futures import ProcessPoolExecutor
import gzip,time,sys,subprocess,json,math,os
import numpy as np
from recovery.env import Skills,execute,corrective,Stop
from benchmark222.freeze import OUT,ROOT,check,digest

class Controller:
    def __init__(self,name,delay):
        self.name=name
        self.lag=deque(maxlen=delay+1)
        self.last=None
        self.latency=[]
        self.child=None
        if name in ('neural','pilot'):
            self.child=subprocess.Popen([sys.executable,'-I','-B',str(ROOT/'benchmark222/worker.py'),name],
                                     stdin=subprocess.PIPE,stdout=subprocess.PIPE,cwd='/',text=True)
            if self.child.stdout.readline().strip()!='ready':raise RuntimeError("worker")
    def close(self):
        if self.child:
            self.child.stdin.close()
            if self.child.wait():raise RuntimeError('inference')
    def __call__(self,x):
        self.lag.append(x)
        obs=self.lag[0]
        start=time.perf_counter_ns()
        if self.child:
            print(json.dumps(obs.tolist()),file=self.child.stdin,flush=True)
            action=np.array(json.loads(self.child.stdout.readline()))
        elif self.name=='corrective':
            action=corrective(obs)
        elif self.name=='hold':
            action=np.zeros(4)
        elif self.name in ('P','PD'):
            # Match the teacher's small-error slope. D acts on measured position, no setpoint kick.
            action=(obs[4:8]-obs[:4])/[5,5,5,.95]
            if self.name=='PD' and self.last is not None:
                action-=.20*(obs[:4]-self.last)/[.62,.62,.62,.145]
            self.last=obs[:4]
            action=np.clip(action,-1,1)
        else:raise ValueError(self.name)
        self.latency.append((time.perf_counter_ns()-start)*1e-6)
        return action


class Instrument(Skills):
    def advance(self,a,carry):
        if self.feedback:
            # Start already contains the applied residual. Superpose it at the new endpoint.
            a=a.copy()
            a[0]+=self.residual*((self.ticks%5+1)/5)
        if carry and not self.pushed and self.carry_ticks==100 and self.c.get('push',0):
            self._d.qvel[7]+=self.c['push']
            self.pushed=self.ticks+1
        try:
            super().advance(a,carry)
        finally:
            sensed=self._d.qpos[:5]+self.encoder.normal(0,self.c.get('encoder_sd',0),5)
            self.encoder_peak=max(self.encoder_peak,float(np.max(abs(sensed-self._d.qpos[:5]))))
            if not np.isfinite(sensed).all():raise Stop('observation')
            if self._d.ncon:
                self.contact_ticks+=1
            if self.trace:self.trace[-1]['request']=a.tolist()
    def move(self,raw,carry):
        if self.now.startswith('close') and self.now not in self.alignment:
            self.alignment[self.now]=float(np.linalg.norm(self.tcp()-self.cup()))
        try:super().move(raw,carry)
        finally:
            if self.trace:
                self.trace[-1].update(tcp=self.tcp().tolist(),ticks=self.ticks)
                if self.both and self.cup()[2]>100:self.lifted=True


def staged(e,ctrl):
    # Original 500 Hz scheduled expert, dynamic physics guards shared; no feedback.
    from simulation.controller import path,plan,stations
    from pi12.control import shape
    from qualification.controlled import reference,Scenario
    from evaluation.score import score
    ref=reference(Scenario(**{k:(e.c['encoder_sd'] if k=='noise' else v) for k,v in e.c.items() if k in Scenario.__annotations__}))
    phases=plan()
    scorer=score(e._m,e._d)
    next(scorer)
    last=None
    for j,a in enumerate(ref,1):
        start=time.perf_counter_ns()
        a=shape(a,j,'staged-v1')
        ctrl.latency.append((time.perf_counter_ns()-start)*1e-6)
        i=path[j-1][0]
        e.station,e.goal,_=phases[i]
        e.goal=np.array(e.goal)
        e.now=f'stage {i} {e.station}'
        carry=i in (4,16,24)
        if last!=i and e.goal[3]==14 and phases[i-1][1][3]==23:
            e.alignment[e.now]=float(np.linalg.norm(e.tcp()-e.cup()))
        last=i
        if j%5==1:
            e.trace.append(dict(task=e.now,goal=e.goal.tolist(),t=e._d.time,raw=None,executed=[]))
        t=e.ticks
        try:e.advance(a,carry)
        finally:
            if e.ticks!=t:e.trace[-1]['executed'].append(e.prev.tolist())
            e.trace[-1].update(q=e._d.qpos.tolist(),ticks=e.ticks,both=e.both,seat=e.support,
                               parameterized=a.tolist(),tcp=e.tcp().tolist())
        if e.both:e.grip=True
        if e.both and e.cup()[2]>100:e.lifted=True
        metrics=next(scorer)
        if i in (10,20,28) and (j==len(path) or path[j][0]!=i):
            e.errors[e.station]=float(np.linalg.norm(e.cup()-np.r_[e.site[e.station],50.]))
    flags=set(metrics['classification'].split('|'))-{'PASS','error'}
    if max(e.errors.values())>2:flags.add('placement')
    if flags:raise Stop('|'.join(sorted(flags)))


def run(job):
    section,case,name=job
    c=dict(case['config'])
    c.setdefault('arm',[0.,0.,0.])
    c.setdefault('reach',[0.,0.,0.])
    if section=='blind':
        # Historical noise is joint encoder SD in radians, not pad-center noise in mm.
        c['encoder_sd']=c.pop('noise')
        c['noise']=0.

    e=Instrument(c,7)
    from qualification.replay import estimate
    e.feedback=name!='staged'
    e.encoder=np.random.default_rng([c['seed'],2])
    e.encoder_peak=0.
    e.residual=(c['pan']-estimate(c['seed'],c['pan'],c['bias'],True))/1000
    e.pushed=e.contact_ticks=0
    e.alignment={}
    e.lifted=False
    ctrl=Controller(name,c.get('delay',0))
    e.reset()
    init=e._d.qpos.tolist()
    start=time.perf_counter()
    try:
        if name=='staged':staged(e,ctrl)
        else:execute(e,ctrl)
        reason='PASS'
    except Stop as exc:
        reason=str(exc)
    finally:ctrl.close()
    seconds=time.perf_counter()-start
    e._done=True
    snapshot=(e._d.time,e._d.qpos.tobytes(),e._d.ctrl.tobytes())
    blocked=False
    try:e.advance(e.prev,False)
    except RuntimeError:blocked=snapshot==(e._d.time,e._d.qpos.tobytes(),e._d.ctrl.tobytes())
    if not blocked:raise RuntimeError("post termination")
    tcp=np.array([t['tcp'] for t in e.trace])
    overshoot=[]
    last=None
    for v in e.trace:
        if last!=v['task']:
            last=v['task']
            direction=np.array(v['goal'][:3])-v['tcp']
            direction/=max(np.linalg.norm(direction),1e-9)
        overshoot.append(float(np.dot(np.array(v['tcp'])-v['goal'][:3],direction)))
    smooth=float(np.sqrt(np.mean(np.diff(tcp,n=2,axis=0)**2))*.001/.01**2) if len(tcp)>2 else None
    stem=f"{c['seed']}-{name}"
    folder=OUT/section
    tmp=folder/(stem+'.tmp')
    with gzip.open(tmp,'wt',compresslevel=1) as f:json.dump(e.trace,f,allow_nan=False)
    target=folder/(stem+'.gz')
    tmp.rename(target)
    result=dict(seed=c['seed'],group=case['group'],name=name,initial=init,reason=reason,pan_residual=e.residual,encoder_peak=e.encoder_peak,
        success=reason=='PASS',grasp=e.grip,lift=e.lifted,placement=e.errors,
        max_error=max(e.errors.values(),default=None),peak_tilt=e.tilt,peak_jaw=e.peak,
        unexpected=int(reason=='contact'),clearance_violation=int(reason.startswith('clearance')),
        clearance=e.clearance,blocked=blocked,overrides=0,carry_ticks=e.carry_ticks,
        contact_ticks=e.contact_ticks,alignment=e.alignment,push_tick=e.pushed,
        smooth=smooth,overshoot=max(overshoot,default=None),wall_s=seconds,sim_s=e._d.time,
        inference_ms=np.percentile(ctrl.latency,[50,95,100]).tolist(),calls=len(ctrl.latency),
        safety=reason not in ('PASS','placement','transport error') and not reason.startswith('timeout'),
        trace=target.name,sha256=digest(target))
    with (folder/(stem+'.json')).open('x') as stream:
        json.dump(result,stream,allow_nan=False)
    return result


def campaign(section,cases,names):
    check()
    folder=OUT/section
    folder.mkdir()
    with ProcessPoolExecutor(7) as pool,(folder/'ledger.jsonl').open('x') as f:
        jobs=[(section,row,n) for row in cases for n in names if n not in row.get('omit',[])]
        for result in pool.map(run,jobs):
            print(json.dumps(result,allow_nan=False),file=f,flush=True)
