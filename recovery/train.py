import json,sys,gzip,hashlib
from pathlib import Path
import numpy as np
import torch
from torch import nn
from recovery.policy import inputs

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'datasets/pi221'
SAVE=ROOT/'models/Lunaris-PI-v0.2-S'
torch.set_num_threads(1)


def train(kind,skill,iteration):
    seed=1321+skill*10+iteration
    torch.manual_seed(seed)
    rng=np.random.default_rng(seed)
    files=[p for p in sorted(DATA.glob('*.gz')) if int(p.name.split('-')[1])<=skill
           and (p.name.startswith('pilot') or int(p.name.split('-')[1])<skill or iteration)]
    xs,ys=[],[]
    for p in files:
        record=json.load(gzip.open(p))
        if record['summary']['reason']!='PASS':continue
        samples=record['samples']
        xs.append(np.array([inputs(np.array(s['x']),kind) for s in samples]))
        ys.append(np.array([s['expert'] for s in samples]))
    x=np.concatenate(xs)
    y=np.concatenate(ys)
    if kind=='goal':
        mean=np.zeros(4)
        sd=np.repeat(max(.25,float(np.sqrt((x*x).mean()))),4)
    else:
        mean=x.mean(0)
        sd=np.maximum(x.std(0),.01)
    xt=torch.tensor((x-mean)/sd,dtype=torch.float32)
    yt=torch.tensor(y,dtype=torch.float32)
    if kind=='gru':
        net=nn.GRU(4,12,batch_first=True)
        head=nn.Linear(12,4)
        params=list(net.parameters())+list(head.parameters())
        offsets=np.cumsum([0]+list(map(len,xs)))
    else:
        n=1 if kind=='goal' else 17
        net=nn.Sequential(nn.Linear(n,24,bias=n!=1),nn.Tanh(),
                          nn.Linear(24,1 if n==1 else 4,bias=n!=1),nn.Tanh())
        params=list(net.parameters())
    opt=torch.optim.Adam(params,lr=.008)
    losses=[]
    for step in range(240):
        if kind=='gru':
            idx=rng.integers(len(xt),size=48)
            start=offsets[np.searchsorted(offsets,idx,side='right')-1]
            idx=np.maximum(start[:,None],idx[:,None]+np.arange(-11,1))
            pred=torch.tanh(head(net(xt[idx])[0]))
        else:
            idx=rng.integers(len(xt),size=256)
            pred=net(xt[idx].reshape(-1,1)).reshape(-1,4) if kind=='goal' else net(xt[idx])
        loss=(pred-yt[idx]).square().mean()
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(params,1,error_if_nonfinite=True)
        opt.step()
        losses.append(loss.item())
    weights={k:v.detach().numpy() for k,v in net.state_dict().items()}
    if kind=='gru':
        weights.update(outw=head.weight.detach().numpy(),outb=head.bias.detach().numpy())
    name=f'{kind}-{skill}-{iteration}'
    file=SAVE/(name+'.npz')
    with file.open('xb') as f:np.savez(f,mean=mean,sd=sd,**weights)
    meta=dict(name=name,seed=seed,episodes=len(xs),samples=len(x),loss=losses,
              sha256=hashlib.sha256(file.read_bytes()).hexdigest())
    (SAVE/(name+'.json')).write_text(json.dumps(meta))
    print(name,len(xs),len(x),np.mean(losses[-10:]),flush=True)


if __name__=='__main__':
    k,it=map(int,sys.argv[1:])
    for kind in (['absolute','gru','goal'] if not it else ['goal']):
        train(kind,k,it)
