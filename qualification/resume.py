import json
from qualification.guarded import run, OUT, schedule, ProcessPoolExecutor, verify

if __name__=="__main__":
    verify()
    file = OUT/"guarded.jsonl"
    lines = file.read_text().splitlines()
    if [json.loads(line)["id"] for line in lines]!=list(range(1,len(lines)+1)):
        raise ValueError("invalid prefix")
    with ProcessPoolExecutor(6) as pool:
        lines.extend(json.dumps(r,allow_nan=False) for r in pool.map(run,list(schedule())[len(lines):]))
    if len(lines)!=206:
        raise RuntimeError("incomplete")
    file.write_text("\n".join(lines)+"\n")
