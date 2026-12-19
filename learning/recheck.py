from learning.rollout import *

rows=[r for r in load()['rows'] if r['split']=='validation' and not r['pilot']]
proc=worker(True)
try:
    with (OUT/'robust.jsonl').open('x') as f:
        for key in ('state','history','window'):
            for i in (0,40,80,1):
                r=run(proc,key,rows[i]['config'],i==1,True)
                print(json.dumps(r),file=f,flush=True)
                print(r['name'],r['steps'],r['terminal']['reason'],flush=True)
finally:
    proc.stdin.close()
    proc.wait()
