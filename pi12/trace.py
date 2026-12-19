import json
import mujoco as mj
import numpy as np
from pilot.run import BASE,ROOT,Controlled,Scenario,reference
from pi12.control import shape
from safety.guard import command,check,Stop

OUT=ROOT/'results/pi12'
DEV=[json.loads((BASE/f'train/{i}/meta.json').read_text()) for i in (100051,100052)]


def trace(row,kind):
    c=Scenario(**row['config'])
    env=Controlled(c)
    env.reset()
    m,d=env._m,env._d
    sub=2 if kind=='half' else 1
    m.opt.timestep=.002/sub
    if kind=='free':
        for side in ('leftPad','rightPad'):
            m.geom(side).contype[0]=0
            m.geom(side).conaffinity[0]=0
    if kind=='tight':
        m.opt.iterations=120
        m.opt.tolerance=1e-14
    if kind=='center':
        d.qpos[7:9]=[.208,.010]
    if kind=='kv12':
        m.actuator_biasprm[5:,2]=-12
    result=dict(seed=c.seed,kind=kind,config=row['config'],kp=m.actuator_gainprm[5:,0].tolist(),
        kv=(-m.actuator_biasprm[5:,2]).tolist(),integrator=int(m.opt.integrator),
        solver=int(m.opt.solver),dt=m.opt.timestep,rows=[],stop=None)
    prev=d.qpos[:7].copy()
    for j,a in enumerate(reference(c),1):
        if j>830: break
        shape(a,j,kind)
        d.ctrl[:]=command(a,prev,m)
        for k in range(sub):
            mj.mj_step(m,d)
            if j>=710:
                contacts=[]
                for n,(u,v) in enumerate(d.contact.geom):
                    w=np.zeros(6)
                    mj.mj_contactForce(m,d,n,w)
                    contacts.append([m.geom(u).name,m.geom(v).name,*w.tolist()])
                result['rows'].append(dict(j=j,t=d.time,request=a.tolist(),executed=d.ctrl.tolist(),
                    delta=(a-prev).tolist(),q=d.qpos[:7].tolist(),v=d.qvel[:7].tolist(),
                    cup=d.qpos[7:].tolist(),force=d.actuator_force.tolist(),
                    constraint=d.qfrc_constraint[:7].tolist(),acc=d.qacc[:7].tolist(),
                    iterations=d.solver_niter.tolist(),warnings=d.warning.number.tolist(),contacts=contacts))
            try:
                check(m,d,env._poses(),'R')
            except Stop as e:
                result['stop']=str(e)
                return result
        prev=a
    return result


if __name__=='__main__':
    for r in DEV:
        for k in ('original','free','half','tight','center','kv12','ramp240','ramp300','stage','staged-v1'):
            x=trace(r,k)
            (OUT/f"trace-{r['id']}-{k}.json").write_text(json.dumps(x))
            print(r['id'],k,x['stop'],max(max(map(abs,t['v'][5:])) for t in x['rows']))
            if k=='original':
                for t in x['rows'][-5:]:
                    print(t['j'],np.round(t['v'][5:],5),np.round(t['force'][5:],3),np.round(t['constraint'][5:],3),[(u,v,round(f,2)) for u,v,f,*_ in t['contacts'] if 'Pad' in u+v][:3])
