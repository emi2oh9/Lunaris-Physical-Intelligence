"""Runtime depends solely on NumPy, frozen parameters and the current skill observation."""
import numpy as np
from collections import deque


def inputs(x,kind):
    if kind=='absolute':return x
    return (x[4:8]-x[:4])/np.array([5.,5.,5.,.95])


class Policy:
    def __init__(self,name,folder):
        self.kind=name.split('-')[0]
        self.w=dict(np.load(folder/(name+'.npz')))
        self.h=np.zeros(12)
        self.window=deque()

    def __call__(self,x):
        w=self.w
        z=(inputs(x,self.kind)-w['mean'])/w['sd']
        if self.kind=='goal':
            # Odd shared-axis MLP has zero output at zero error, with no bias terms.
            h=np.tanh(z[:,None]*w['0.weight'][:,0])
            return np.tanh(h@w['2.weight'][0])
        if self.kind=='gru':
            a,b,c=np.split(w['weight_ih_l0']@z+w['bias_ih_l0'],3)
            u,v,t=np.split(w['weight_hh_l0']@self.h+w['bias_hh_l0'],3)
            reset,update=1/(1+np.exp(-np.array([a+u,b+v])))
            self.h=update*self.h+(1-update)*np.tanh(c+reset*t)
            return np.tanh(w['outw']@self.h+w['outb'])
        h=np.tanh(w['0.weight']@z+w['0.bias'])
        return np.tanh(w['2.weight']@h+w['2.bias'])
