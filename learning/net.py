import torch
from torch import nn

CONFIGS={
    'smoke':([64,64],[],.002,512,1),
    'state':([256,256,128],[],.001,1024,8),
    'history':([192,192,96],[10,40,100,200],.0015,512,10),
    'window':([256,192,128],[5,20,50,100,180,300],.001,512,14),
}


def network(key):
    layers=[]
    sizes,lags,*_=CONFIGS[key]
    width=36*(1+len(lags))
    for size in sizes:
        layers.extend((nn.Linear(width,size),nn.SiLU()))
        width=size
    return nn.Sequential(*layers,nn.Linear(width,7))


def scaling(key,s):
    scale=s['scale'].copy()
    if key=='window':
        scale*=10
    return scale
