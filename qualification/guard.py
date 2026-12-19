"""PI-0.2 measured-state rules. PI-0.1 command bounds remain unchanged."""
import numpy as np
from safety.guard import Stop, LOW, HIGH, SPEED
from qualification.replay import retention


class Monitor:
    def __init__(self):
        self.transients = []

    def check(self,m,d,poses,station,phase,previous,step):
        if any(d.warning.number) or not np.isfinite(np.r_[d.qpos,d.qvel,d.time,poses.ravel()]).all():
            raise Stop("solver")
        if np.any((d.qpos[:7]<m.jnt_range[:7,0]) | (d.qpos[:7]>m.jnt_range[:7,1])):
            raise Stop("position")
        if np.any(abs(d.qvel[:5]) > SPEED[:5]):
            raise Stop("velocity")
        jaws = d.qvel[5:7]
        if np.any(abs(jaws) > .06):
            if (phase != 2 or len(self.transients)>=2 or np.any(jaws < -.08)
                    or np.any(jaws > 0) or not np.all(d.ctrl[5:7] < previous[5:7])
                    or d.ctrl[5] != d.ctrl[6]):
                raise Stop("velocity")
            self.transients.append(dict(step=step,velocity=jaws.tolist()))
        if np.any((poses[:,:3]<LOW) | (poses[:,:3]>HIGH)):
            raise Stop("workspace")
        cup = m.body("cup").id
        for a,b in d.contact.geom:
            if m.geom_bodyid[b] == cup:
                a,b = b,a
            if m.geom_bodyid[a]!=cup or m.geom(b).name not in ("leftPad","rightPad",station):
                raise Stop("contact")
        retention(d,m,phase)
