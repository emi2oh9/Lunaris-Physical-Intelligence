import json,math,shutil,hashlib
from pathlib import Path
import numpy as np
from learning.restrict import ROOT

BASE=ROOT/'results/pi21'
MODEL=ROOT/'models/Lunaris-PI-v0.1-S'
LAGS=dict(state=[],history=[10,40,100,200],window=[5,20,50,100,180,300])


def export():
    s=np.load(BASE/'train/stats.npz')
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="320" viewBox="0 0 960 320">',
         '<rect width="960" height="320" fill="#101e2a"/><g fill="white" font-family="sans-serif">',
         '<text x="20" y="28">Lunaris PI v0.1-S · scaled MSE (log scale) · teal training / amber validation</text>']
    for i,(key,lags) in enumerate(LAGS.items()):
        train,val=[json.loads((BASE/d/(key+'.json')).read_text()) for d in ('train','validation')]
        best=min(val,key=lambda r:r['loss'])
        print(key,best,sum(r['seconds'] for r in train))
        w=BASE/'train'/f"{key}-{best['epoch']}.npz"
        out=MODEL/key
        out.mkdir(exist_ok=True)
        shutil.copyfile(w,out/'weights.npz')
        np.savez(out/'normalization.npz',mean=s['mean'],sd=s['sd'],scale=s['scale']*(10 if key=='window' else 1))
        cfg=dict(name=MODEL.name,variant=key,lags=lags,anchor=10 if key=='window' else 1,frequency=100,
                 validation=best,nonlinearity='SiLU',seed=8731,
                 hashes={n:hashlib.sha256((out/n).read_bytes()).hexdigest() for n in ('weights.npz','normalization.npz')})
        (out/'config.json').write_text(json.dumps(cfg,indent=2))
        left=70+310*i
        svg.append(f'<text x="{left}" y="62">{key}</text>')
        for p in [2,3,4,5]:
            y=85+60*(p-2)
            svg.append(f'<path d="M{left} {y}h225" stroke="#334558"/><text x="{left-45}" y="{y+4}" font-size="12">1e-{p}</text>')
        for data,color in [(train,'#4fd2bf'),(val,'#ffbd62')]:
            pts=' '.join(f"{left+225*r['epoch']/(len(train)-1)},{85+60*(-math.log10(r['loss'])-2)}" for r in data)
            svg.append(f'<polyline points="{pts}" stroke="{color}" fill="none" stroke-width="2.5"/>')
        svg.append(f'<text x="{left}" y="303">Epoch 0 – {len(train)-1}</text>')
    (BASE/'curves.svg').write_text(''.join(svg)+'</g></svg>')


if __name__=='__main__':
    export()
