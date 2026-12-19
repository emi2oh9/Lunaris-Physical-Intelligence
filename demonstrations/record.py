import gzip
import json
from pathlib import Path
from simulation.source import ROOT, MANIFEST, digest
from simulation.controller import expert
from environments.transfer import Transfer


def record(config, output):
    cfg = json.loads(Path(config).read_text())
    if set(cfg) != {"case", "schema", "seed"} or cfg["case"] != "nominal" or cfg["schema"] != 1:
        raise ValueError("Unsupported experiment")
    env = Transfer()
    obs, _ = env.reset(seed=cfg["seed"])
    tmp = output.with_suffix(".partial")
    with tmp.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as stream:
        def emit(**row):
            stream.write((json.dumps(row, allow_nan=False, separators=(",", ":")) + "\n").encode())
        emit(config=cfg, source=digest(MANIFEST), observation=obs)
        for action in expert(cfg["seed"]):
            obs, _, done, _, info = env.step(action)
            emit(observation=obs, **info)
            if done:
                break
        else:
            raise RuntimeError("Incomplete episode")
    tmp.replace(output)
    return info


if __name__ == "__main__":
    result = record(ROOT / "configs/smoke.json", ROOT / "datasets/smoke.jsonl.gz")
    print(result)
    if not result["success"]:
        raise SystemExit(1)
