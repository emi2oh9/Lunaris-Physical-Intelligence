import sys,time,json,random
import numpy as np
import torch
from net import CONFIGS,network,scaling
from stats import TRAIN,data,files
from features import history
from probe import verify,ROOT

VAL=ROOT/'results/pi21/validation'


def batches(key,role,epoch,s):
    _,lags,_,batch,_=CONFIGS[key]
    rng=np.random.default_rng(4242+epoch)
    fs=files(role)
    if role=='train':
        rng.shuffle(fs)
        fs=fs[:1 if key=='smoke' else 96]
    elif key=='smoke':
        fs=fs[:2]
    for k in range(0,len(fs),12):
        blocks=[]
        for f in fs[k:k+12]:
            x,y,p=data(f)
            if key=='window':
                p=p[np.maximum(0,np.arange(len(p))-9)]
            z=history((x-s['mean'])/s['sd'],lags)
            blocks.append(np.column_stack((z,(y-p)/scaling(key,s))))
        block=np.concatenate(blocks).astype('float32')
        if role=='train':
            rng.shuffle(block)
        for i in range(0,len(block),batch):
            b=torch.from_numpy(block[i:i+batch])
            yield b[:,:-7],b[:,-7:]


def main():
    role,task,key=sys.argv[1:4]
    train=role=='train'
    assert (train and task in ('fit','smoke')) or (role=='validation' and task=='evaluate')
    verify(role)
    seed=8731
    random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(3)
    torch.use_deterministic_algorithms(True)
    s=dict(np.load(TRAIN/'stats.npz'))
    model=network(key)
    _,lags,lr,batch,epochs=CONFIGS[key]
    # Explicit Adam update avoids loading optional compiler and accelerator components.
    params=list(model.parameters())
    moments=[(torch.zeros_like(p),torch.zeros_like(p)) for p in params]
    steps=0
    best=float('inf')
    stale=0
    curve=[]
    for epoch in range(epochs):
        start=time.perf_counter()
        file=TRAIN/f'{key}-{epoch}.npz'
        if not train:
            if not file.exists(): break
            w=np.load(file)
            model.load_state_dict({k:torch.from_numpy(w[k]) for k in model.state_dict()})
        model.train(train)
        n=0
        total=peak=0.
        errors=torch.zeros(7,dtype=torch.float64)
        for x,y in batches(key,role,epoch,s):
            with torch.set_grad_enabled(train):
                residual=model(x)-y
                loss=residual.square().mean()
            if not torch.isfinite(loss):
                raise ValueError('nonfinite loss')
            if train:
                model.zero_grad(set_to_none=True)
                loss.backward()
                norm=torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True)
                peak=max(peak,norm.item())
                steps+=1
                rate=lr*(.2 if epoch>=epochs*2/3 else 1.)
                with torch.no_grad():
                    for p,(m,v) in zip(params,moments):
                        m.lerp_(p.grad,.1)
                        v.mul_(.999).addcmul_(p.grad,p.grad,value=.001)
                        p.addcdiv_(m,(v/(1-.999**steps)).sqrt().add_(1e-8),value=-rate/(1-.9**steps))
            n+=len(x)
            total+=loss.item()*len(x)
            errors+=residual.detach().abs().sum(0)
        metric=total/n
        row=dict(epoch=epoch,loss=metric,mae=(errors.numpy()*scaling(key,s)/n).tolist(),
                 max_gradient=peak,examples=n,seconds=time.perf_counter()-start)
        curve.append(row)
        if train:
            np.savez(file,**{k:v.detach().numpy() for k,v in model.state_dict().items()})
        print(key,role,epoch,metric,flush=True)
        ( (TRAIN if train else VAL)/(key+'.json')).write_text(json.dumps(curve))
        if metric<best*.999:
            stale=0
            best=metric
        else:
            stale+=1
        if stale>=3: break
