"""Direct predicate checks only. Synthetic scorer minima are not integration evidence."""
import json
from unittest.mock import patch
from types import SimpleNamespace
import numpy as np
from pi121.protocol import protocol,OUT
from qualification.controlled import Controlled,Scenario
from qualification.replay import LIMITS
from qualification.schema import validate
from safety.guard import check,command,Stop
from evaluation import score as scoring
from simulation.controller import plan


def run():
    protocol()
    env=Controlled(Scenario(740000))
    obs,_=env.reset()
    d,m=env._d,env._m
    base=d.qpos[:7].copy()
    poses=env._poses()
    rows=[]

    def test(label,bound,sign,call,reason,step=None):
        edge=np.nextafter(float(bound),sign*np.inf) if not step else bound+sign*step
        inside=np.nextafter(float(bound),-sign*np.inf) if not step else bound-sign*step
        for name,value,expected in [('inside',inside,None),('equal',bound,None),
                                    ('transient',edge,reason),('recovered',bound,None),
                                    ('material',bound+sign*max(abs(bound)*.1,1e-6),reason),
                                    ('sustained1',edge,reason),('sustained2',edge,reason)]:
            actual=None
            try:
                call(float(value))
            except (Stop,ValueError) as exc:
                actual=str(exc)
            rows.append(dict(test=label,side=sign,limit=bound,condition=name,value=float(value),
                             expected=expected,actual=actual,passed=actual==expected))

    # Isolate slew from absolute ranges to avoid binary64 cancellation at nonzero offsets.
    bounds=np.tile([-4.,4.],(7,1))
    wide=SimpleNamespace(actuator_ctrlrange=bounds,jnt_range=bounds)
    for sign in (-1,1):
        side=int(sign>0)
        for i in range(7):
            def velocity(v):
                d.qvel[i]=v
                try: check(m,d,poses,'R')
                finally: d.qvel[i]=0
            test(f'dq{i}',sign*(1.5 if i<5 else .06),sign,velocity,'velocity')
            def position(v):
                d.qpos[i]=v
                try: check(m,d,poses,'R')
                finally: d.qpos[i]=base[i]
            test(f'q{i}',m.jnt_range[i,side],sign,position,'position')
            def action(v):
                a=base.copy()
                a[i]=v
                command(a,a,m)
            bound=(max if sign<0 else min)(m.actuator_ctrlrange[i,side],m.jnt_range[i,side])
            test(f'action{i}',bound,sign,action,'range')
            def slew(v):
                a=np.zeros(7)
                a[i]=v
                command(a,np.zeros(7),wide)
            test(f'slew{i}',sign*(.003 if i<5 else .00012),sign,slew,'slew')
        for body in range(2):
            for axis,limits in enumerate(zip([.02,-.2,.03],[.24,.05,.20])):
                def workspace(v):
                    p=poses.copy()
                    p[body,axis]=v
                    check(m,d,p,'R')
                test(f'xyz{body}-{axis}',limits[side],sign,workspace,'workspace')
        def clock(v):
            validate(dict(obs,time=v),base,0,LIMITS,m.ngeom)
        test('time',sign*1e-10,sign,clock,'Invalid schema at 0')
    # Execute the real terminal predicate with one sample per phase and controlled minima.
    for phase,limit in [(0,5.),(4,10.)]:
        def clearance(v):
            with patch.object(scoring,'path',[(i,None) for i in range(len(plan()))]):
                gen=scoring.score(m,d)
                next(gen)
                for _ in range(len(plan())-1):
                    next(gen)
                mins=gen.gi_frame.f_locals['mins']
                mins.clear()
                mins[f'{phase}:cup']=[v,'bottom','deck',0]
                if next(gen)['clearance_flags']:
                    raise Stop('clearance')
        test('clearance',limit,-1,clearance,'clearance',.00001)
    return rows


if __name__=='__main__':
    rows=run()
    print(len(rows),sum(not x['passed'] for x in rows))
    print([x for x in rows if not x['passed']][:2])
    with (OUT/'boundaries.json').open('x') as f:
        json.dump(rows,f,allow_nan=False)
