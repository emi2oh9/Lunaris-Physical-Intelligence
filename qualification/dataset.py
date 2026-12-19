import json
import gzip
from dataclasses import asdict
from qualification.controlled import Scenario, Controlled, reference
from simulation.source import ROOT, MANIFEST, digest

CONFIG = ROOT/"configs/partitions.json"


def registry():
    groups = {k:Scenario(**v) for k,v in json.loads(CONFIG.read_text()).items()}
    if set(groups)!= {"train","validation","heldout"}:
        raise ValueError("partition")
    for keys in (("seed",),("x","y"),("ox","oy"),("od",)):
        if len({tuple(getattr(c,k) for k in keys) for c in groups.values()})!=len(groups):
            raise ValueError("shared group")
    return groups


def partition(c):
    for name,expected in registry().items():
        if c==expected:
            return name
    raise ValueError("unregistered scenario")


def record(c, folder):
    split = partition(c)
    name = f"qualification-{c.seed}"
    env = Controlled(c)
    obs,_ = env.reset()
    file = folder/(name+".jsonl.gz")
    with file.open("wb") as raw, gzip.GzipFile(filename="",fileobj=raw,mode="wb",mtime=0) as stream:
        def emit(row):
            stream.write((json.dumps(row,allow_nan=False,separators=(",",":"))+"\n").encode())
        emit(dict(observation=obs))
        for n,a in enumerate(reference(c),1):
            obs,_,done,_,info = env.step(a)
            emit(dict(observation=obs,**info))
            if done:
                break
        else:
            raise RuntimeError("missing termination")
    return dict(episode=name,seed=c.seed,scenario=asdict(c),source=digest(MANIFEST),
                controller="PI02-reference-v1",observation_schema="sensor22-v1",action_schema="position7-v1",
                success=info["success"],failure=None if info["success"] else info["reason"],
                partition=split,steps=n,sha256=digest(file),interventions=env.events,qualification_only=True)


if __name__=="__main__":
    folder = ROOT/"datasets"
    rows = [record(c,folder) for c in registry().values()]
    (folder/"qualification.json").write_text(json.dumps(rows,indent=2))
    print([(r["partition"],r["steps"],r["failure"]) for r in rows])
