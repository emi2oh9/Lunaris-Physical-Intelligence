"""Simulation-only skill runner, millimetres, 100 Hz targets and 500 Hz guards."""
import math
import numpy as np
import mujoco as mj
from simulation.controller import ik,stations,unit
from qualification.model import build
from safety.guard import check,command,Stop
from qualification.replay import retention,LIMITS
from qualification.schema import validate
from environments.transfer import Transfer


class Skills(Transfer):
    def __init__(self,c,skill):
        self.c=c
        self.skill=skill
        self._m=m=build(c['mass'],c['mu'],c['od'],(c['ox'],c['oy']),c['response'])
        self._pose_data=mj.MjData(m)
        self.site={k:np.array(v,dtype=float) for k,v in stations.items()}
        self.site['O']+=[c['ox'],c['oy']]
        self.names=[m.geom(i).name for i in range(m.ngeom)]
        cup=m.body('cup').id
        pairs=[]
        for a in range(m.ngeom):
            body=m.geom_bodyid[a]
            if not m.geom_contype[a] or body<2:continue
            for b in range(m.ngeom):
                other=m.geom_bodyid[b]
                if other==0 or (body==cup and 5<=other<=6 and m.geom_contype[b]):
                    pairs.append((a,b))
        self.A,self.B=np.array(pairs).T
        self.radii=m.geom_rbound[self.A]+m.geom_rbound[self.B]+.06
        self.skip={k:np.array([m.geom_bodyid[a]==cup and self.names[b].startswith(k) for a,b in pairs])
                   for k in self.site}

    def reset(self):
        c=self.c
        self.rng=np.random.default_rng([c['seed'],7])
        self._d=d=mj.MjData(self._m)
        self.station=s='W' if self.skill==5 else 'O' if self.skill==6 else 'R'
        xy=self.site[s]+[c['x'],c['y']]
        d.qpos[7:10]=np.r_[xy,50.05]/1000
        angle=math.radians(c['yaw'])/2
        d.qpos[10:14]=[math.cos(angle),0,0,math.sin(angle)]
        xyz=np.r_[xy,50.]
        if self.skill in (1,2,7):
            xyz=np.r_[self.site[s],120. if self.skill!=2 else 82.]+c['arm']
        else:
            xyz[:2]+=np.array(c['arm'][:2])*.025
        self.tgt=np.r_[xyz,23.]
        self.prev=d.qpos[:7]=ik(*self.tgt)
        mj.mj_forward(self._m,d)
        self.vel=np.zeros(4)
        self._done=False
        self.ticks=0
        self.clearance=1e6
        self.peak=0.
        self.tilt=0.
        self.trace=[]
        self.sample=[]
        self.now='setup'
        self.both=False
        self.support=False
        self.grip=False
        self.carry_ticks=0
        self.errors={}
        self.held=False
        self.minforce=1e6
        check(self._m,d,self._poses(),s)

    def tcp(self):
        # Cached solver position has one 2 ms step of lag.
        return 500*(self._d.geom('leftPad').xpos+self._d.geom('rightPad').xpos)

    def cup(self):
        return self._d.qpos[7:10]*1000

    def distance(self,carry):
        m,d=self._m,self._d
        diff=d.geom_xpos[self.A]-d.geom_xpos[self.B]
        for i in np.flatnonzero((np.einsum('ij,ij->i',diff,diff)<self.radii**2)&~self.skip[self.station]):
            mm=round(1000*mj.mj_geomDistance(m,d,self.A[i],self.B[i],.06,None),5)
            self.clearance=min(mm,self.clearance)
            if mm<(10 if carry else 5):
                raise Stop('clearance '+self.names[self.A[i]]+' '+self.names[self.B[i]])

    def advance(self,a,carry):
        if self.done:raise RuntimeError('terminal')
        self._done=True
        m,d=self._m,self._d
        a=command(a,self.prev,m)
        d.ctrl[:]=a
        mj.mj_step(m,d)
        self.prev=a
        self.ticks+=1
        poses=self._poses()
        self.peak=max(self.peak,*abs(d.qvel[5:7]))
        check(m,d,poses,self.station)
        obs=dict(time=d.time,sensor=dict(q=d.qpos[:7].tolist(),dq=d.qvel[:7].tolist(),
             gap=float(sum(d.qpos[5:7])),target=[*(self.goal[:3]/1000).tolist(),1.,0.,0.,0.]),
             privileged=dict(tool=poses[0].tolist(),cup=poses[1].tolist(),contacts=d.contact.geom.tolist()))
        validate(obs,a,self.ticks,LIMITS,m.ngeom)
        if self.ticks%10==1:self.distance(carry)
        tilt=math.degrees(math.acos(np.clip(d.body('cup').xmat[8],-1,1)))
        self.tilt=max(self.tilt,tilt)
        if tilt>3:raise Stop('tilt')
        names={self.names[i] for pair in d.contact.geom for i in pair}
        self.both={'leftPad','rightPad'}<=names
        self.support=self.station in names
        if carry or self.held:
            retention(d,m,4)
            if carry:self.carry_ticks+=1
        self._done=False

    def move(self,raw,carry):
        # 4 normalized velocity components, independent of task, no goal lookup.
        raw=np.asarray(raw,dtype=float)
        if raw.shape!=(4,) or not np.isfinite(raw).all():raise Stop('invalid')
        bounded=np.clip(raw,-1,1)*[.62,.62,.62,.145]
        self.vel+=np.clip(bounded-self.vel,[-.09]*3+[-.025],[.09]*3+[.025])
        start=self.prev.copy()
        self.tgt+=self.vel
        goal=ik(*self.tgt)
        rec=dict(task=self.now,goal=self.goal.tolist(),t=self._d.time,raw=raw.tolist(),
                 parameterized=goal.tolist(),executed=[])
        self.trace.append(rec)
        for k in range(1,6):
            n=self.ticks
            try:
                self.advance(start+(goal-start)*(k/5),carry)
            finally:
                if self.ticks!=n:rec['executed'].append(self.prev.tolist())
                rec.update(q=self._d.qpos.tolist(),both=self.both,seat=self.support)

    def features(self):
        actual=np.r_[self.tcp(),self.tgt[3]]
        actual[:3]+=self.rng.normal(0,self.c['noise'],3)
        # Privileged pad center feedback. Use a command-space aperture target for preload.
        perceived=.6*actual+.4*self.tgt
        return np.r_[perceived,self.goal,self.vel,self.cup(),float(self.both),float(self.support)]


def corrective(x):
    # Finite velocity servo on measured distance, bounded by stopping distance.
    err=x[4:8]-x[:4]
    speeds=np.array([.62,.62,.62,.145])
    desired=np.tanh(err/[5.,5.,5.,.95])
    if x[15] and err[3]<0:desired[3]*=.7
    return desired


def stage(e,label,xyz,g,predict,carry=False,mode='',limit=360):
    e.now=label
    stable=0
    for _ in range(limit):
        e.goal=np.r_[xyz() if callable(xyz) else xyz,g]
        x=e.features()
        if not np.isfinite(x).all():raise Stop('observation')
        raw=predict(x)
        e.move(raw,carry)
        err=np.linalg.norm(e.tcp()-e.goal[:3])
        good=err<.45 and abs(e.tgt[3]-g)<.07
        if mode=='close':
            good=good and e.both
        if mode=='release':
            good=good and not e.both and e.support
        if mode=='lift':
            good=good and e.both and not e.support and abs(e.cup()[2]-xyz[2])<1
        stable=stable+1 if good else 0
        if stable>=(12 if mode in ('close','release','lift') else 4):return
    raise Stop('timeout '+label)


def execute(e,p):
    k=e.skill
    def point(s,z,inset=0):
        return np.r_[e.site[s]-inset*unit[s],z]
    def align():
        return np.r_[e.cup()[:2],50.]
    if k==1:
        stage(e,'reach',point('R',102)+e.c['reach'],23,p)
        return
    if k in (2,7):
        stage(e,'align R',align,23,p)
        if k==2:return
    def grasp(s,fn):
        stage(e,'close '+s,align(),14,fn,mode='close')
        e.grip=True
    def lift(s,fn):
        xy=e.tcp()[:2]
        if s=='D':
            stage(e,'raise D',np.r_[xy,55.],14,fn,mode='lift')
            e.held=True
            stage(e,'withdraw D',point('D',55,32),14,fn)
            xy=point('D',55,32)[:2]
        stage(e,'lift '+s,np.r_[xy,120.],14,fn,mode='lift')
        e.held=True
    def transport(s):
        e.station=s
        stage(e,'carry '+s,point(s,120,32 if s=='D' else 0),14,p,carry=True)
        if np.linalg.norm(e.cup()-e.goal[:3])>2:raise Stop('transport error')
    def place(s):
        if s=='D':
            stage(e,'approach D',point(s,55,32),14,p)
            stage(e,'insert D',point(s,55),14,p)
        e.held=False
        stage(e,'lower '+s,point(s,50),14,p)
        stage(e,'release '+s,point(s,50),23,p,mode='release')
        e.errors[s]=float(np.linalg.norm(e.cup()-point(s,50)))
        if e.errors[s]>2:raise Stop('placement')
    s=e.station
    if k>=4 and k<=6:
        grasp(s,corrective)
        if k>=5:lift(s,corrective)
        e.setup_ticks=e.ticks
        if k==4:lift(s,p)
        if k==5:transport('O')
        if k==6:place('O')
        return
    grasp(s,p)
    if k==3:return
    for dst in 'DWO':
        if s!='R':grasp(s,p)
        lift(s,p)
        transport(dst)
        place(dst)
        s=dst
