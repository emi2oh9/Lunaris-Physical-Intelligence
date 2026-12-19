import json,numpy as np,torch
from pathlib import Path
from learning.infer import Policy,ROOT
from learning.features import history
x=np.load(ROOT/'results/pi20/validation/200015.npy')
results={}
for key in ['state','history','window']:
    p=Policy(key)
    z=history((x[:,:36]-p.s['mean'])/p.s['sd'],p.cfg['lags'])
    y=torch.tensor(z,dtype=torch.float32)
    for i in (0,2,4,6):
        y=torch.nn.functional.linear(y,torch.tensor(p.w[f'{i}.weight']),torch.tensor(p.w[f'{i}.bias']))
        if i!=6:y=torch.nn.functional.silu(y)
    predicted=[]
    for obs in x[:,:36]:
        prev=p.actions[0] if p.actions else obs[:7]
        predicted.append(p.predict(obs)-prev)
    results[key]=np.max(abs(predicted-y.numpy()*p.s['scale']),axis=0).tolist()
print(results)
(ROOT/'results/pi221/equivalence.json').write_text(json.dumps(results))
