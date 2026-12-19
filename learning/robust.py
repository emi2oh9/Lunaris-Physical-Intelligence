"""Standalone NumPy policy. JSON lines on stdin: reset with variant name, then observation vectors."""
import json,sys,hashlib
from pathlib import Path
from collections import deque
import numpy as np

ROOT=Path(__file__).resolve().parents[1]


class Policy:
    def __init__(self,key,reset):
        self.reset=np.asarray(reset,dtype=float)
        if key not in ('state','history','window'):
            raise ValueError(key)
        path=ROOT/'models/Lunaris-PI-v0.1-S'/key
        self.cfg=json.loads((path/'config.json').read_text())
        for file,sha in self.cfg['hashes'].items():
            if hashlib.sha256((path/file).read_bytes()).hexdigest()!=sha:
                raise ValueError("model checksum")
        self.s=dict(np.load(path/'normalization.npz'))
        self.w=dict(np.load(path/'weights.npz'))
        self.obs=deque(maxlen=301)
        self.actions=deque(maxlen=self.cfg['anchor'])

    def predict(self,x):
        x=np.asarray(x,dtype=np.float64)
        if x.shape!=(36,) or not np.isfinite(x).all():
            raise ValueError('observation')
        if not self.actions:
            self.actions.extend([self.reset]*self.actions.maxlen)
        z=(x-self.s['mean'])/self.s['sd']
        z[11]=0.0  # wrist roll velocity is effectively constant during demonstrations
        self.obs.append(np.clip(z,-4,4))
        h=np.concatenate([self.obs[max(-len(self.obs),-1-k)] for k in [0]+self.cfg['lags']]).astype('float32')
        for i in range(0,8,2):
            h=np.einsum('ij,j->i',self.w[f'{i}.weight'],h)+self.w[f'{i}.bias']
            if i!=6:
                h=h/(1+np.exp(-np.clip(h,-80,80)))
        a=self.actions[0]+h*self.s['scale']
        self.actions.append(a)
        return a


def main():
    for denied in ('simulation/controller.py','pi12/control.py','configs/pi12.json',
                   'results/pi21/train/stats.npz','results/pi20/train','results/pi20/validation',
                   'datasets/PI13-staged-v1-strict-500/manifest.json','results/pi12/fresh.jsonl'):
        try:
            (ROOT/denied).stat()
        except PermissionError:
            continue
        raise RuntimeError('worker not isolated')
    for line in sys.stdin:
        x=json.loads(line)
        if isinstance(x,dict):
            policy=Policy(x["key"],x["reset"])
            print('true',flush=True)
        else:
            print(json.dumps(policy.predict(x).tolist(),allow_nan=False),flush=True)


if __name__=='__main__':
    main()
