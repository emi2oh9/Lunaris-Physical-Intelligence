"""R4.2 campaign.py nominal trajectory and calibration, adapted for external stepping."""
import math
import numpy as np
S = np.array([38.8353, 0])
stations = dict(R=[208,10],D=[190.7,-74.9],W=[136.2,-138.4],O=[57.9,-168.1])
unit = {k:(v-S)/np.linalg.norm(v-S) for k,v in stations.items()}
def ik(x,y,z,g):
    r=math.hypot(x-S[0],y)
    pan=-math.atan2(y,x-S[0])-math.asin(.1778/r)
    u=math.sqrt(r*r-.1778**2)-29-30.3992
    v=z+48+61.1-116.6
    a,b=math.hypot(112.57,28),math.hypot(134.9,5.2)
    bend=math.acos((u*u+v*v-a*a-b*b)/(2*a*b))
    alpha=math.atan2(v,u)+math.atan2(b*math.sin(bend),a+b*math.cos(bend))
    lift=math.atan2(112.57,28)-alpha
    elbow=math.atan2(5.2,134.9)-alpha+bend-lift
    return np.array([pan,lift,elbow,math.pi/2-lift-elbow,1.619476,g/1000,g/1000])

def plan():
    points=[]
    def add(k,z,g,n,inset=0):
        points.append((k,[*(stations[k]-inset*unit[k]),z,g],n))
    for src,dst in zip('RDW','DWO'):
        if src=='R': add(src,120,23,150)
        if src=='D': add(src,50,23,350)
        else: add(src,50,23,500)
        add(src,50,14,180)
        if src=='D':
            add(src,55,14,160)
            add(src,55,14,350,32)
        add(src,120,14,550,32 if src=='D' else 0)
        add(dst,120,14,750,32 if dst=='D' else 0)
        if dst=='D':
            add(dst,55,14,550,32)
            add(dst,55,14,350)
        add(dst,50,14,160 if dst=='D' else 550)
        add(dst,50,23,200)
        if dst=='D': add(dst,50,23,350,32)
        else: add(dst,120,23,500)
        add(dst,points[-1][1][2],23,200,32 if dst=='D' else 0)
    return points
def trajectory():
    prev=np.array(plan()[0][1])
    for i,(k,p,n) in enumerate(plan()):
        for t in np.arange(1,n+1)/n:
            yield i,ik(*(prev+(p-prev)*(t*t*(3-2*t))))
        prev=np.array(p)
path=list(trajectory())

def expert(seed):
    readings = np.random.default_rng(9000 + seed).uniform(-.08, .08, 3)
    correction = 1000 * math.asin(np.mean(readings) / 169) / 1000
    for _, q in path:
        ctrl = q.copy()
        ctrl[0] -= correction
        yield ctrl
