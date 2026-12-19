import gzip,json
import numpy as np
from pilot.run import BASE,load,digest,ROOT


def project(obs,research=False):
    s=obs['sensor']
    values=[*s['q'],*s['dq'],s['gap'],*s['target']]
    if research:
        values.extend(obs['privileged']['cup'])
        values.extend(obs['privileged']['tool'])
    return tuple(values)


def ramp(previous,request):
    a,b=np.array(previous,dtype=float),np.array(request,dtype=float)
    if a.shape!=(7,) or b.shape!=(7,) or not np.isfinite([a,b]).all():
        raise ValueError("invalid target")
    return [a+(b-a)*(i/5) for i in range(1,6)]


def training_inputs(seed,research=False):
    allowed={r['config']['seed'] for r in load()['rows'] if r['pilot'] and r['split']=='train'}
    if type(seed)!=int or seed not in allowed:
        raise ValueError("reserved")
    manifest=BASE/'manifest.json'
    if digest(manifest)!=json.loads((ROOT/'results/pi11/audit.json').read_text())['manifest']:
        raise ValueError("manifest drift")
    meta=next(r for r in json.loads(manifest.read_text()) if r['id']==seed)
    file=BASE/'train'/str(seed)/'steps.gz'
    if not meta['terminal']['success'] or meta['events'] or digest(file)!=meta['hash']:
        raise ValueError("quarantined")
    with gzip.open(file) as stream:
        for i,line in enumerate(stream):
            if i%5==0 and i<meta['attempts']:
                yield project(json.loads(line)[0],research)
