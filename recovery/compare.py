"""Offline representation ablation. Fit ridge baselines to the same corrective transitions.
Only expert qualification recordings used for out-of-sample scoring, never final dev.
"""
import json,gzip
import numpy as np
from recovery.design import DATA,OUT


def extract(files):
    for f in files:
        d=json.load(gzip.open(f))
        if d['summary']['reason']!='PASS':continue
        trace=d['trace']
        X=[];Y=[];U=[]
        for s in d['samples']:
            j=s['frame']
            if j==0:continue
            now=np.array(trace[j]['parameterized'])
            prev=np.array(trace[j-1]['parameterized'])
            x=np.array(s['x'])
            X.append(np.r_[x,prev,np.tanh((x[4:8]-x[:4])/[5,5,5,.95])])
            Y.append(np.r_[now,now-prev,(now-prev)/.01])
            U.append(s['network'])
        if len(X)>20:
            yield np.array(X),np.array(Y),np.array(U)


def stack(files):
    parts=[]
    for x,y,u in extract(files):
        chunks=np.stack([u[k:k+len(u)-19] for k in range(20)],axis=1)
        parts.append((x[:-19],y[:-19],chunks.reshape(len(chunks),80)))
    return [np.concatenate(v) for v in zip(*parts)]


def main():
    x,y,u=stack(sorted(DATA.glob('pilot*.gz')))
    xt,yt,ut=stack(sorted(OUT.glob('expert-*-expert-*.gz')))
    mean=x.mean(0)
    sd=x.std(0).clip(.0001)
    def z(features):
        return np.column_stack(((features-mean)/sd,np.ones(len(features))))
    a,b=z(x),z(xt)
    coef=np.linalg.solve(a.T@a+np.eye(a.shape[1])*.1,a.T@np.column_stack((y,u)))
    pred=b@coef
    result=dict(fit=len(x),test=len(xt),chunks={})
    for j,key in enumerate(['absolute','increment','velocity']):
        scale=.01 if j==2 else 1.
        err=(pred[:,7*j:7*j+7]-yt[:,7*j:7*j+7])*scale
        result[key]=dict(mae=abs(err).mean(0).tolist(),
                         would_exceed_slew=int(np.any(abs(err+yt[:,7:14])>[.003*5]*5+[.00012*5]*2,axis=1).sum()))
    for n in (1,5,10,20):
        result['chunks'][n]=abs(pred[:,21:21+4*n]-ut[:,:4*n]).reshape(-1,4).mean(0).tolist()
    (OUT/'actions.json').write_text(json.dumps(result,indent=1))
    print(result)


if __name__=='__main__':main()
