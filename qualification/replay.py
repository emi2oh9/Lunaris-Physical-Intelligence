"""Fixed expert forensic replay. No policy or external command input."""
import json
import math
from collections import deque
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import mujoco as mj
from simulation.source import ROOT, REPORT, MANIFEST, snapshot
from simulation.adapter import initial
from simulation.controller import path
from environments.transfer import Transfer, STATIONS
from evaluation.score import score
from safety.guard import Stop, check, command
from qualification.model import build, schedule
from qualification.schema import validate

LIMITS = json.loads((ROOT/"configs/comparison.json").read_text())
OUT = ROOT/"results"


def group(case):
    kind = case[1]
    if kind in ("control", "paired"):
        return "calibration"
    if kind in ("operating", "id_check"):
        return "operating" if case[7] >= 32 else "sensitivity"
    return kind


def estimate(seed, pan, bias, enabled):
    readings = 169*math.sin(pan/1000) + bias + np.random.default_rng(9000+seed).uniform(-.08,.08,3)
    return 1000*math.asin(np.mean(readings)/169) if enabled else 0


def retention(d, m, phase):
    if phase not in (4, 16, 24):
        return
    pads = set()
    wrench = np.zeros(6)
    for n, (a,b) in enumerate(d.contact.geom):
        if m.geom_bodyid[b] == m.body("cup").id:
            a,b = b,a
        if m.geom_bodyid[a] == m.body("cup").id:
            name = m.geom(b).name
            if name not in ("leftPad", "rightPad"):
                raise Stop("retention")
            mj.mj_contactForce(m,d,n,wrench)
            if wrench[0] > 0:
                pads.add(name)
    if len(pads) != 2:
        raise Stop("retention")


def replay(case):
    i, kind, mass, mu, pan, lag, seed, od, bias, enabled = case
    correction = estimate(seed, pan, bias, enabled)
    # Use PI observation and pose code without exposing a switch on Transfer.step.
    env = Transfer.__new__(Transfer)
    env._m = m = build(mass, mu, od)
    env._d = d = initial(m, seed)
    env._pose_data = mj.MjData(m)
    env._index = 0
    previous = d.qpos[:7].copy()
    validate(env._observe(env._poses()), previous, 0, LIMITS, m.ngeom)
    scorer = score(m,d)
    next(scorer)
    history = deque(maxlen=lag+1)
    events = {}

    def flag(reason, step):
        item = events.setdefault(reason, dict(first=step, last=step, count=0))
        item.update(last=step, count=item["count"]+1)

    for j, (phase,q) in enumerate(path,1):
        ctrl = q.copy()
        ctrl[0] += (pan-correction)/1000
        history.append(d.qpos[:5].copy())
        if lag:
            ctrl[:5] += .25*(q[:5]-history[0])
        if not np.all((ctrl>=m.actuator_ctrlrange[:,0]) & (ctrl<=m.actuator_ctrlrange[:,1])):
            raise ValueError("R4.2 command bounds")
        try:
            command(ctrl, previous, m)
        except Stop as exc:
            flag(str(exc), j)
        previous = ctrl
        d.ctrl[:] = ctrl
        mj.mj_step(m,d)
        env._index = j
        poses = env._poses()
        validate(env._observe(poses), ctrl, j, LIMITS, m.ngeom)
        try:
            check(m,d,poses,STATIONS[phase])
        except Stop as exc:
            flag(str(exc), j)
        try:
            retention(d,m,phase)
        except Stop as exc:
            flag(str(exc), j)
        metrics = next(scorer)
    metrics.update(id=i,kind=kind,g=mass,mu=mu,pan_mrad=pan,delay_ms=2*lag,
                   seed=seed,od=od,bias_mm=bias,estimate_mrad=correction,residual_mrad=pan-correction)
    return dict(group=group(case), scenario=case, replay=metrics, steps=j, duration_s=d.time,
                termination=metrics["classification"], monitor=events, interventions=[])


def compare(row):
    r = row["replay"]
    i = r["id"]
    a = json.loads((REPORT/f"evidence/run{i:03}.json").read_text())["summary"]
    delta = {k:r[k]-v for k,v in a.items() if type(v) in (float,int)}
    mismatch = [k for k,v in a.items() if
                (abs(r[k]-v)>LIMITS["absolute_numeric"] if type(v) is float else r[k]!=v)]
    if row["steps"] != LIMITS["steps"]:
        mismatch.append("steps")
    failed = r["classification"] != "PASS"
    if failed != (i in LIMITS["expected_failures"]):
        mismatch.append("outcome")
    return dict(row, archived=a, delta=delta, mismatch=mismatch,
                status="regression" if mismatch else "expected_failure" if failed else "match")


def main():
    baseline = json.loads(MANIFEST.read_text())
    if snapshot()!=baseline or len(baseline["sha256"])!=242:
        raise RuntimeError("Source mismatch")
    with ProcessPoolExecutor(6) as pool, (OUT/"ledger.jsonl").open("w") as f:
        for row in pool.map(replay, schedule()):
            result = compare(row)
            print(json.dumps(result,allow_nan=False), file=f, flush=True)
            if result["mismatch"] or row["replay"]["id"]%20==0:
                print(row["replay"]["id"],result["mismatch"],flush=True)
    if snapshot()!=baseline:
        raise RuntimeError("Source changed")


if __name__ == "__main__":
    main()
