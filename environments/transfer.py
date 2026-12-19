import mujoco as mj
import numpy as np
from simulation import adapter
from simulation.controller import stations, path, plan
from safety.guard import Stop, command, check
from evaluation.score import score

STATIONS = [k for k, _, _ in plan()]


class Transfer:
    def __init__(self):
        self._m = adapter.load()
        self._done = True

    @property
    def done(self):
        return self._done

    def reset(self, *, seed=1):
        self._done = True
        if type(seed) is not int or not 1 <= seed <= 100:
            raise ValueError("Expected nominal seed 1..100")
        self._d = adapter.initial(self._m, seed)
        self._pose_data = mj.MjData(self._m)
        self._previous = self._d.qpos[:7].copy()
        self._score = score(self._m, self._d)
        next(self._score)
        self._index = 0
        poses = self._poses()
        check(self._m, self._d, poses, "R")
        self._done = False
        return self._observe(poses), {"seed": seed}

    def _poses(self):
        # Forward just the integrated pose without changing campaign contact caches.
        cache = self._pose_data
        cache.qpos[:] = self._d.qpos
        mj.mj_kinematics(self._m, cache)
        return np.array([np.r_[cache.body(k).xpos, cache.body(k).xquat]
                         for k in ("gripper", "cup")])

    def _observe(self, poses):
        d = self._d
        phase = path[min(self._index, len(path)-1)][0]
        goal = "D" if phase <= 10 else "W" if phase <= 20 else "O"
        target = [v / 1000 for v in stations[goal]] + [.05, 1., 0., 0., 0.]
        return dict(time=d.time, phase=phase,
                    sensor=dict(q=d.qpos[:7].tolist(), dq=d.qvel[:7].tolist(),
                                gap=float(sum(d.qpos[5:7])), target=target),
                    privileged=dict(tool=poses[0].tolist(), cup=poses[1].tolist(),
                                    contacts=d.contact.geom.tolist()))

    def emergency_stop(self):
        self._done = True
        return dict(reason="emergency", success=False, executed=None)

    def step(self, action):
        if self.done:
            raise RuntimeError("Reset required")
        self._done = True  # fail closed on any exception
        phase = path[self._index][0]
        try:
            a = command(action, self._previous, self._m)
        except Stop as error:
            return self._observe(self._poses()), 0., True, False, dict(
                reason=str(error), success=False, executed=None)
        self._d.ctrl[:] = a
        mj.mj_step(self._m, self._d)
        self._previous = a
        self._index += 1
        poses = self._poses()
        info = dict(executed=a.tolist(), reason=None, success=False)
        try:
            check(self._m, self._d, poses, STATIONS[phase])
        except Stop as error:
            info["reason"] = str(error)
        else:
            metrics = next(self._score)
            if metrics is not None:
                info.update(metrics=metrics, reason=metrics["classification"],
                            success=metrics["classification"] == "PASS")
        self._done = info["reason"] is not None
        return self._observe(poses), float(info["success"]), self.done, False, info
