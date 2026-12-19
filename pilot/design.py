import json, hashlib
from dataclasses import asdict
from qualification.controlled import Scenario, sample
from simulation.source import ROOT

FILE=ROOT/'configs/pi11.json'


def sha(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,allow_nan=False).encode()).hexdigest()


def design():
    rows=[]
    for j,(split,n,k,x,o,od) in enumerate([
        ('train',1000,70,(-.35,.05),(-.35,.05),(31.99,32.15)),
        ('validation',200,15,(.06,.22),(.06,.22),(32.16,32.29)),
        ('heldout',200,15,(.23,.55),(.23,.65),(32.3,32.5))]):
        for i in range(n):
            c=sample(100000*(j+1)+i,dict(x=x,y=(-.4,.4),ox=o,oy=(-.4,.4),od=od,
                yaw=(-4,4),mass=(10,30),mu=(.35,.8),pan=(-12,12),bias=(-.15,.15),
                noise=(0,.0005),response=(.97,1.03)))
            rows.append(dict(split=split,group=f"{split}-{i//5}",pilot=i<k,config=asdict(c)))
    fresh=[]
    for i in range(32):
        seed=800000+i
        group=['nominal','variation','boundary','negative'][i//8]
        if i<8:
            c=sample(seed,dict(x=(-.5,.5),y=(-.5,.5)))
        elif i<16:
            c=Scenario(seed,x=.3*(-1)**i,y=(i-12)*.1,mass=[10,30][i%2],
                       mu=[.3,.8][i//2%2],od=[32,32.5][i//4%2],pan=12*(-1)**i)
        elif i<24:
            c=Scenario(seed,x=(-1)**i*[.45,.55,.75,1.0][i//2%4],od=32.5,mass=30,mu=.3)
        else:
            c=Scenario(seed,bias=3*(-1)**i if i<28 else 0,mu=.05,mass=30,x=(i-28)*.1)
        fresh.append(dict(group=group,config=asdict(c)))
    return dict(version=1,rows=rows,fresh=fresh)


def load():
    data=json.loads(FILE.read_text())
    if sha(data)!=FILE.with_suffix('.lock').read_text().strip() or data!=design():
        raise ValueError("scenario drift")
    return data


if __name__=='__main__':
    data=design()
    with FILE.open('x') as f:
        json.dump(data,f,indent=1)
    with FILE.with_suffix('.lock').open('x') as f:
        print(sha(data),file=f)
