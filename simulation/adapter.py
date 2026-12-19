import mujoco as mj
import numpy as np
from simulation.source import REPORT, verify
from simulation.controller import path


def load():
    verify()
    return mj.MjModel.from_xml_path(str(REPORT / "candidate.xml"))


def initial(model, seed):
    data = mj.MjData(model)
    data.qpos[:7] = path[0][1]
    data.qpos[7:9] += np.random.default_rng(seed).uniform(-.0005, .0005, 2)
    mj.mj_forward(model, data)
    return data
