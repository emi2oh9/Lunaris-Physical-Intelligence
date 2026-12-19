"""Run with -I. Fixed vector protocol and no simulation, campaign or expert imports."""
import json,sys,os
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from policy import Policy
if any(s.startswith(('simulation','recovery.env','pi12','mujoco')) for s in sys.modules):
    raise RuntimeError('unexpected import')
policy=Policy(sys.argv[1],here.parent/'models/Lunaris-PI-v0.2-S')
for line in sys.stdin:
    x=np.asarray(json.loads(line))
    if x.shape!=(17,) or not np.isfinite(x).all():raise ValueError('features')
    print(json.dumps(policy(x).tolist(),allow_nan=False),flush=True)
