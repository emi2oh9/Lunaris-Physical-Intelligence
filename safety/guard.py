import numpy as np

SPEED = np.array([1.5]*5 + [.06]*2)
DELTA = SPEED * .002
LOW = [.02, -.2, .03]
HIGH = [.24, .05, .20]


class Stop(ValueError):
    pass


def command(action, previous, model):
    try:
        a = np.asarray(action)
        if a.shape != (7,) or a.dtype.kind not in "iuf":
            raise Stop("schema")
        a = a.astype(float)
    except (ValueError, TypeError, OverflowError) as exc:
        raise Stop("schema") from exc
    if not np.isfinite(a).all():
        raise Stop("nonfinite")
    for bounds in (model.actuator_ctrlrange, model.jnt_range[:7]):
        if np.any((a < bounds[:, 0]) | (a > bounds[:, 1])):
            raise Stop("range")
    if np.any(abs(a - previous) > DELTA):
        raise Stop("slew")
    return a


def check(m, d, poses, station):
    if any(d.warning.number) or not np.isfinite(np.r_[d.qpos, d.qvel, d.time, poses.ravel()]).all():
        raise Stop("solver")
    if np.any((d.qpos[:7] < m.jnt_range[:7, 0]) | (d.qpos[:7] > m.jnt_range[:7, 1])):
        raise Stop("position")
    if np.any(abs(d.qvel[:7]) > SPEED):
        raise Stop("velocity")
    if np.any((poses[:, :3] < LOW) | (poses[:, :3] > HIGH)):
        raise Stop("workspace")
    cup = m.body("cup").id
    for a, b in d.contact.geom:
        if m.geom_bodyid[b] == cup:
            a, b = b, a
        if m.geom_bodyid[a] != cup or m.geom(b).name not in ("leftPad", "rightPad", station):
            raise Stop("contact")
