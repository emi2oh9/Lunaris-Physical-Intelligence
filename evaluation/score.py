"""Streaming R4.2 campaign.py scoring. Resume once per completed mj_step."""
import math
import numpy as np
import mujoco as mj
from simulation.controller import stations, path, plan


def score(m, d):
    force_min=1e6
    force_max=0
    wrench=np.zeros(6)
    names=[m.geom(i).name or m.body(m.geom_bodyid[i]).name+str(i) for i in range(m.ngeom)]
    cup=m.body('cup').id
    targets=[p[0] for p in plan()]
    pairs={}
    for a,name in enumerate(names):
        body=m.geom_bodyid[a]
        if not m.geom_contype[a] or body<2: continue
        group='cup' if body==cup else 'cable' if name=='cable' else 'wrist' if body in (5,6) else 'finger' if body>6 else 'arm'
        for b,other in enumerate(names):
            if group=="cup" and 5<=m.geom_bodyid[b]<=6 and m.geom_contype[b]:
                pairs[a,b]=("tool_to_cup",other)
            if m.geom_bodyid[b]!=0: continue
            if group=="cup" and other[0] in "RDWO":
                pairs[a,b]=("seat"+other[0],other)
                continue
            pairs[a,b]=(group,other)
    A,B=np.array(list(pairs)).T
    # Bounding sphere screening before exact distances.
    radii=m.geom_rbound[A]+m.geom_rbound[B]+.06
    mins={}
    bad={}
    tilt=over=limits=0
    review={}
    for j, (i, _) in enumerate(path):
        yield None
        limits+=int(np.any((d.qpos[:7]<m.jnt_range[:7,0])|(d.qpos[:7]>m.jnt_range[:7,1])))
        angle=math.degrees(math.acos(min(1,max(-1,d.xmat[cup,8]))))
        tilt=max(tilt,angle)
        over+=int(angle>3)
        bilateral=set()
        support=set()
        forces=[0.,0.]
        for number,(a,b) in enumerate(d.contact.geom):
            if m.geom_bodyid[b]==cup: a,b=b,a
            if m.geom_bodyid[a]==cup:
                if names[b].endswith('Pad'):
                    bilateral.add(names[b])
                    mj.mj_contactForce(m,d,number,wrench)
                    forces[int(names[b]=="rightPad")]+=float(wrench[0])
                    continue
                if names[b] in stations and names[b]==targets[i]:
                    support.add(names[b])
                    continue
            key=f'{i}:{names[a]}-{names[b]}'
            bad[key]=bad.get(key,0)+1
        if i in (4,16,24):
            force_min=min(force_min,*forces)
            force_max=max(force_max,*forces)
        rec=review.setdefault(i,dict(steps=0,both_free=0,peak_tilt=0,min_z=999))
        rec.update(steps=rec['steps']+1,both_free=rec['both_free']+int(len(bilateral)==2 and not support),
                   peak_tilt=max(rec['peak_tilt'],angle),min_z=min(rec['min_z'],1000*d.xpos[cup,2]))
        if j%10==0:
            delta=d.geom_xpos[A]-d.geom_xpos[B]
            for h in np.flatnonzero(np.einsum('ij,ij->i',delta,delta)<radii**2):
                a,b=A[h],B[h]
                group,other=pairs[a,b]
                if group.startswith("seat") and group[-1]==targets[i]: continue
                dist=1000*mj.mj_geomDistance(m,d,a,b,.06,None)
                if dist>=60: continue
                for label in [group]+(['nozzle'] if other in ('tip','tube') else []):
                    key=f'{i}:{label}'
                    if key not in mins or dist<mins[key][0]: mins[key]=[round(dist,5),names[a],other,j]
        if j==len(path)-1 or path[j+1][0]!=i:
            rec.update(xyz=(1000*d.xpos[cup]).round(5).tolist(),support=sorted(support),gap=sum(d.qpos[5:7])*1000)
    result = dict(min_pad_N=force_min, max_pad_N=force_max, peak_deg=tilt,
                tilt_steps=over,limit_steps=limits,unexpected_points=sum(bad.values()))
    for i,k in enumerate(x[0] for x in plan()):
        if i and plan()[i][1:]==plan()[i-1][1:]: continue
        if i and plan()[i][1]==plan()[i-1][1] and k in 'DWO':
            xyz=review[i]['xyz']
            result[k+'_mm']=math.dist(xyz,[*stations[k],50])
            result[k+'_seated']=review[i]['support']==[k]
    for i in (4,16,24):
        result[f'carry{i}']=review[i]['both_free']
    violates={k:v for k,v in mins.items() if v[0]<(10 if int(k.split(':')[0]) in (4,16,24) else 5)}
    result['clearance_flags']=len(violates)
    failures=[]
    for label,flag in [
        ("seat",any(not result[k+"_seated"] for k in "DWO")),
        ("error",any(result[k+"_mm"]>2 for k in "DWO")),
        ("grip",force_min<=0 or any(result[f"carry{i}"]!=750 for i in (4,16,24))),
        ("contact",bad),("clearance",violates),("tilt",over),("limit",limits),
        ("solver",any(d.warning.number))]:
        if flag: failures.append(label)
    result['classification']='|'.join(failures) or 'PASS' 
    yield result
