from benchmark222.freeze import *
from recovery.policy import Policy
import gzip


def curve(p):
    z=np.linspace(0,50,50001)
    w=p.w
    a=w['0.weight'][:,0]/w['sd'][0]
    b=w['2.weight'][0]
    hidden=np.tanh(z[:,None]*a)
    y=np.tanh(hidden@b)
    slope=(1-y*y)*((1-hidden*hidden)@(a*b))
    return dict(gain=float(slope[0]),arm_mm_per_mm=float(slope[0]*.62/5),
                jaw_mm_per_mm=float(slope[0]*.145/.95),
                points={str(k):float(y[round(k*1000)]) for k in (0,.01,.1,.5,1,2,3,5,10,20,30,50)},
                max_abs_tanh_diff=float(abs(y-np.tanh(z)).max()),min_slope=float(slope.min()),
                negative=int(sum(slope<0)),first95=float(z[np.argmax(y>=.95)]))


if __name__=='__main__':
    check()
    p=Policy(KEY,MODEL)
    q=Policy(KEY,OUT/'no-aggregation')
    out=dict(selected=curve(p),pilot=curve(q))
    for label,folder,pattern in [('train',ROOT/'datasets/pi221','*.gz'),('dev',ROOT/'results/pi221','dev-7-expert*.gz')]:
        x=[];y=[]
        for file in folder.glob(pattern):
            d=json.load(gzip.open(file))
            for s in d['samples']:
                x.append(s['x'])
                y.append(s['network'] if label=='dev' else s['expert'])
        x=np.array(x)
        z=(x[:,4:8]-x[:,:4])/[5,5,5,.95]
        metrics=dict(n=len(x),bounds=np.max(abs(z),axis=0).tolist())
        for name,fn in [('selected',p),('pilot',q)]:
            pred=np.array([fn(t) for t in x])
            metrics[name]=dict(mae=np.mean(abs(pred-y),axis=0).tolist(),max_error=np.max(abs(pred-y),axis=0).tolist())
        out[label]=metrics
    put(OUT/'response.json',out)
    print(out['selected'],out['dev'])
