"""Guarded policy environment for new research scenarios."""
from dataclasses import dataclass, asdict
import math
import numpy as np
import mujoco as mj
from environments.transfer import Transfer
from simulation.source import verify
from simulation.controller import path, stations
from simulation.adapter import initial
from evaluation.score import score
from safety.guard import Stop, check
from qualification.model import build
from qualification.replay import estimate, retention, LIMITS
from qualification.schema import policy, validate

RANGES = dict(x=(-2,2), y=(-2,2), ox=(-3,3), oy=(-3,3), yaw=(-15,15),
              mass=(10,30), od=(31.5,33), mu=(.05,.8), pan=(-12,12),
              bias=(-3,3), noise=(0,.001), response=(.9,1.1))


@dataclass(frozen=True)
class Scenario:
    seed: int
    x: float = 0
    y: float = 0
    ox: float = 0
    oy: float = 0
    yaw: float = 0
    mass: float = 15
    od: float = 32
    mu: float = .8
    pan: float = 0
    bias: float = 0
    noise: float = 0
    response: float = 1

    def __post_init__(self):
        if type(self.seed) is not int or not 10000 <= self.seed < 1000000:
            raise ValueError("Research seed")
        for key, (low, high) in RANGES.items():
            v = getattr(self,key)
            if type(v) not in (int,float) or not low <= v <= high:
                raise ValueError(key)


def sample(seed, ranges):
    rng = np.random.default_rng([seed,1])
    values = {}
    for key,(a,b) in sorted(ranges.items()):
        low,high = RANGES[key]
        if not low <= a <= b <= high:
            raise ValueError(key)
        values[key] = rng.uniform(a,b)
    return Scenario(seed,**values)


def reference(c):
    correction = estimate(c.seed,c.pan,c.bias,True)
    for _,q in path:
        a = q.copy()
        a[0] += (c.pan-correction)/1000
        yield a


class Controlled(Transfer):
    def __init__(self, scenario):
        verify()
        self._done = True
        self._c = c = scenario
        self._m = build(c.mass,c.mu,c.od,(c.ox,c.oy),c.response)
        self.events = []

    def reset(self):
        self._done = True
        c = self._c
        self._rng = np.random.default_rng([c.seed,2])
        self._d = d = initial(self._m,c.seed)
        # Research positions replace nominal jitter, allowing disjoint support.
        d.qpos[7:9] = np.array([208+c.x,10+c.y])/1000
        angle = math.radians(c.yaw)/2
        d.qpos[10:14] = [math.cos(angle),0,0,math.sin(angle)]
        mj.mj_forward(self._m,d)
        self._pose_data = mj.MjData(self._m)
        self._previous = d.qpos[:7].copy()
        self._score = score(self._m,d)
        next(self._score)
        self._index = 0
        poses = self._poses()
        check(self._m,d,poses,"R")
        obs = self._observe(poses)
        validate(obs,self._previous,0,LIMITS,self._m.ngeom)
        self._done = False
        return obs, {"seed":c.seed}

    def _observe(self,poses):
        obs = super()._observe(poses)
        s = obs["sensor"]
        c = self._c
        if obs["phase"] > 20:
            s["target"][:2] = [(stations["O"][0]+c.ox)/1000,(stations["O"][1]+c.oy)/1000]
        if c.noise:
            s["q"][:5] = (np.array(s["q"][:5])+self._rng.normal(0,c.noise,5)).tolist()
        return obs

    def _log(self,reason):
        self._done = True
        self.events.append(dict(step=self._index,reason=reason,time=self._d.time))

    def emergency_stop(self):
        self._log("emergency")
        return super().emergency_stop()

    def step(self,action):
        if self.done:
            raise RuntimeError("Reset required")
        # Accept plain data only. Never invoke array conversion hooks on policy objects.
        if not ((type(action) is np.ndarray and action.dtype.kind in "iuf") or
                (type(action) in (list,tuple) and all(type(x) in (int,float) for x in action))):
            action = None
        obs, reward, done, truncated, info = super().step(action)
        self._done = True
        if info["executed"] is not None:
            try:
                validate(obs,self._previous,self._index,LIMITS,self._m.ngeom)
                if not info["reason"] or "metrics" in info:
                    retention(self._d,self._m,path[self._index-1][0])
            except (ValueError,Stop) as exc:
                info.update(reason=str(exc),success=False)
                done = True
        if done and "metrics" not in info:
            self._log(info["reason"])
            info["intervention"] = self.events[-1]
        elif "metrics" in info:
            # The output fixture moves as a unit. R4.2 scores O at the last step.
            c = self._c
            m = info["metrics"]
            m["O_mm"] = math.dist((1000*self._d.body("cup").xpos).round(5),
                                  [57.9+c.ox,-168.1+c.oy,50])
            failures = [s for s in m["classification"].split("|") if s not in ("PASS","error")]
            if any(m[k+"_mm"]>2 for k in "DWO"):
                failures.append("error")
            m["classification"] = "|".join(failures) or "PASS"
            info.update(reason=m["classification"],success=not failures)
        self._done = done
        return obs,float(info["success"]),done,truncated,info

    def decide(self,fn,obs):
        return self.step(fn(policy(obs)))
