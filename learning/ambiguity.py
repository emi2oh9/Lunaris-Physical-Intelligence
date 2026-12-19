import numpy as np,json
from learning.prepare import DEST
from simulation.source import ROOT
s=np.load(ROOT/'results/pi21/train/stats.npz')
a=np.load(DEST/'train/100070.npy')
z=(a[:,:36]-s['mean'])/s['sd']
u=a[:,36:]
du=np.diff(u,axis=0,prepend=u[:1])/s['scale']
pairs=[]
for i in range(60,len(z)):
    dist=np.linalg.norm(z[:i-50]-z[i],axis=1)
    j=int(dist.argmin())
    if dist[j]<.2:
        pairs.append([float(np.linalg.norm(du[i]-du[j])),float(dist[j]),i,j])
pairs.sort(reverse=True)
(DEST/'ambiguity.json').write_text(json.dumps(dict(match_count=len(pairs),examples=pairs[:10])))
print(len(pairs),pairs[:2])
