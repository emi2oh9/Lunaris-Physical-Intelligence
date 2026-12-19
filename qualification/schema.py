import math
import numpy as np


def policy(obs):
    s = obs["sensor"]
    return tuple([*s["q"], *s["dq"], s["gap"], *s["target"]])


def validate(obs, action, index, limits, ngeom):
    s, p = obs["sensor"], obs["privileged"]
    poses = s["target"], p["tool"], p["cup"]
    if (any(len(v) != 7 for v in (s["q"], s["dq"], *poses))
            or len(policy(obs)) != 22 or action.shape != (7,) or action.dtype != np.float64
            or abs(obs["time"] - index * limits["step_seconds"]) > limits["clock_seconds"]
            or not all(type(x) is float and math.isfinite(x)
                       for x in (*policy(obs), *p["cup"], *p["tool"], obs["time"], *action.tolist()))
            or any(abs(math.hypot(*v[3:])-1) > limits["quaternion_norm"] for v in poses)
            or any(len(pair) != 2 or any(not 0 <= i < ngeom for i in pair) for pair in p["contacts"])):
        raise ValueError(f"Invalid schema at {index}")
