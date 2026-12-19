"""One fresh inference process per NN episode, JSON vectors only."""
import sys,json
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'recovery'))
from policy import Policy
if any(s.startswith(('mujoco','recovery.env','simulation','qualification','pi12')) for s in sys.modules):
    raise RuntimeError("expert import")
path={'neural':root/'models/Lunaris-PI-v0.2-S','pilot':root/'results/pi222/no-aggregation'}[sys.argv[1]]
p=Policy('goal-7-0',path)
print('ready',flush=True)
for line in sys.stdin:
    x=np.array(json.loads(line))
    if x.shape!=(17,) or not np.isfinite(x).all():raise ValueError("observation")
    print(json.dumps(p(x).tolist(),allow_nan=False),flush=True)
