"""Isolate shape arithmetic from model building, physics and early termination."""
import json,time,statistics
from pi12.control import shape,path
from pi12.audit import OUT

if __name__=='__main__':
    results={}
    for mode in ('strict','staged-v1'):
        samples=[]
        for _ in range(25):
            start=time.process_time_ns()
            for j,(_,q) in enumerate(path,1):
                a=q.copy()
                if mode!='strict':
                    shape(a,j,mode)
            samples.append((time.process_time_ns()-start)/1e6)
        results[mode]=samples
        print(mode,statistics.median(samples))
    (OUT/'timing.json').write_text(json.dumps(results))
