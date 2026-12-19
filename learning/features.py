"""No simulation dependencies. Fixed instructed final goal, never the phase-selected waypoint."""
import numpy as np

def project(obs,c):
    s,p=obs['sensor'],obs['privileged']
    return np.array([*s['q'],*s['dq'],s['gap'],(57.9+c['ox'])/1000,(-168.1+c['oy'])/1000,
                     .05,1.,0.,0.,0.,*p['cup'],*p['tool']],dtype=np.float64)


def history(x,lags):
    return np.concatenate([x]+[x[np.maximum(0,np.arange(len(x))-k)] for k in lags],axis=1)
