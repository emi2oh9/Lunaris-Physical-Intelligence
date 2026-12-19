import numpy as np
import sys,json
from probe import ROOT,verify

TRAIN=ROOT/'results/pi21/train'
SCALE=np.array([.006,.008,.008,.009,.0001,.0004,.0004])


def files(split):
    return sorted((ROOT/'results/pi20'/split).glob('*.npy'))


def data(file):
    a=np.load(file,mmap_mode='r')
    x,y=a[:,:36],a[:,36:]
    # Only the first transition uses sensed reset angles.
    prev=np.vstack([x[0,:7],y[:-1]])
    return x,y,prev


def main():
    role=sys.argv[1]
    verify(role)
    if role=='train':
        xx=np.zeros((37,37))
        xy=np.zeros((37,7))
        total=0
        for f in files(role):
            x,y,p=data(f)
            z=np.column_stack((x,np.ones(len(x))))
            xx+=np.einsum("ni,nj->ij",z,z)
            xy+=np.einsum("ni,nj->ij",z,y-p)
            total+=len(x)
        mean=xx[-1,:36]/total
        sd=np.sqrt(np.maximum(np.diag(xx)[:36]/total-mean**2,0))
        sd=np.maximum(sd,.001)
        linear=np.linalg.solve(xx+np.eye(37)*1e-5,xy)
        np.savez(TRAIN/'stats.npz',mean=mean,sd=sd,linear=linear,constant=xy[-1]/total,
                 sequence=data(files(role)[0])[1],scale=SCALE)
        print(total)
    else:
        s=np.load(TRAIN/'stats.npz')
        err=np.zeros((3,7))
        n=0
        for f in files(role):
            x,y,p=data(f)
            for i,a in enumerate([p+s['constant'],p+np.einsum("ni,ij->nj",np.column_stack((x,np.ones(len(x)))),s["linear"]),s['sequence']]):
                err[i]+=np.abs(a-y).sum(axis=0)
            n+=len(y)
        print(n,err/n)
        (ROOT/'results/pi21/validation/baselines.json').write_text(json.dumps((err/n).tolist()))
