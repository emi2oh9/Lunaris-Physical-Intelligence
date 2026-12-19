import json,sys,platform,hashlib
import numpy as np
import mujoco
from simulation.source import ROOT,digest,verify

OUT=ROOT/'results/pi222'
MODEL=ROOT/'models/Lunaris-PI-v0.2-S'
KEY='goal-7-0'
FILES=['recovery/'+n+'.py' for n in ('env','worker','policy')]+[
 'simulation/controller.py','simulation/adapter.py','simulation/source.py','safety/guard.py',
 'qualification/model.py','qualification/schema.py','qualification/replay.py','qualification/controlled.py',
 'pi12/control.py','evaluation/score.py','environments/transfer.py','configs/comparison.json','docs/source.json',
 'configs/recovery.json','recovery/design.py','recovery/train.py','pi12/lock.py','pilot/design.py']


def hashes(names):
    return {str(n):digest(ROOT/n) for n in names}


def put(path,data):
    with path.open('x') as f: json.dump(data,f,indent=2,allow_nan=False)
    with path.with_suffix('.sha256').open('x') as f:print(digest(path),file=f)


def checked(path):
    if digest(path)!=path.with_suffix('.sha256').read_text().strip():
        raise ValueError(path)
    obj=json.loads(path.read_text())
    if hashes(obj['files'])!=obj['files']:raise ValueError('frozen file changed')
    return obj


def check():
    verify()
    obj=checked(OUT/'candidate.json')
    if obj['runtime']!=runtime():raise ValueError('runtime')
    return obj


def runtime():
    return dict(mujoco=mujoco.__version__,numpy=np.__version__,python=platform.python_version(),
                machine=platform.machine())


if __name__=='__main__':
    verify()
    for f in MODEL.glob('*.npz'):
        assert digest(f)==json.loads(f.with_suffix('.json').read_text())['sha256']
    for k in ['state','history','window']:
        p=ROOT/'models/Lunaris-PI-v0.1-S'/k
        epoch=json.loads((p/'config.json').read_text())['validation']['epoch']
        assert digest(p/'weights.npz')==digest(ROOT/f'results/pi21/train/{k}-{epoch}.npz')
    old=list((ROOT/'results/pi21/train').glob('*.npz'))+list(MODEL.glob('*.npz'))
    for f in old:
        with np.load(f) as s: assert all(np.isfinite(s[k]).all() for k in s.files)
    put(OUT/'candidate.json',dict(model='Lunaris-PI-v0.2-S',checkpoint=KEY,runtime=runtime(),
        files=hashes(FILES+[str(f.relative_to(ROOT)) for f in old]+[str((MODEL/(KEY+'.json')).relative_to(ROOT))])))
