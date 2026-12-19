"""Causal interpolation of sampled expert commands. Retain every contact transition."""
import json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from simulation.controller import expert, path
from environments.transfer import Transfer
from qualification.replay import OUT, retention
from safety.guard import Stop


def trial(args):
    seed,hz = args
    stride = 500//hz
    env = Transfer()
    obs,_ = env.reset(seed=seed)
    current = np.array(obs["sensor"]["q"])
    last = None
    events, errors, tracking = [], [], []
    for j,ref in enumerate(expert(seed)):
        if j%stride == 0:
            start, goal = current, ref
        current = start+(goal-start)*((j%stride+1)/stride)
        obs,_,done,_,info = env.step(current)
        if info["executed"] is not None:
            errors.append(current-ref)
            tracking.append(obs["sensor"]["q"]-ref)
            try:
                retention(env._d,env._m,path[j][0])
            except Stop:
                done = True
                info.update(reason="retention",success=False)
                env.emergency_stop()
        pairs = sorted(set(tuple(sorted(pair)) for pair in obs["privileged"]["contacts"]))
        if pairs!=last:
            names = [[env._m.geom(a).name,env._m.geom(b).name] for a,b in pairs]
            events.append([j+1,names])
            last = pairs
        if done:
            break
    def rms(data):
        x = np.array(data)
        return [float(np.sqrt(np.mean(x[:,:5]**2))),float(1000*np.sqrt(np.mean(x[:,5:]**2)))]
    bilateral = [i for i,names in events if {"leftPad","rightPad"} <= {n for pair in names for n in pair}]
    return dict(seed=seed,hz=hz,steps=j+1,decision_interval_ms=2*stride,
                ramp_completion_ms=2*(stride-1),command_rms=rms(errors),tracking_rms=rms(tracking),
                first_bilateral_step=min(bilateral,default=None),transitions=events,terminal=info)


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(trial,[(s,h) for s in (1,50,100) for h in (500,100,50,20,10)]))
    (OUT/"rates.json").write_text(json.dumps(rows,allow_nan=False))
    for r in rows:
        print(r["seed"],r["hz"],r["steps"],r["terminal"]["reason"],r["first_bilateral_step"],r["tracking_rms"])
