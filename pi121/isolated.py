"""One locked isolation control for each masked response. No change to original results."""
import json,sys
from pi121.protocol import protocol,OUT,ROOT,digest,sha
from pi121.inject import run

FILE=ROOT/'configs/pi121-isolation.json'


def definitions():
    cases=[]
    for row in protocol()['faults']:
        if row['id']=='loss':
            row['config']['seed']=711001
            row['unloaded']=True
            cases.append(row)
        elif row['id']=='clearance':
            row['config']['seed']=711002
            row['value']=[.1362,-.1384,.053]
            row['surface']='W'
            cases.append(row)
    return dict(cases=cases,original=digest(OUT/'faults.jsonl'),inject=digest(ROOT/'pi121/inject.py'),
                rationale="Both original faults witnessed, both terminated by higher priority interlock before intended monitor. Invalid isolation only. Remove preload by starting slides at .014 with zero speed. Use inactive W seat at z=.03. Same timing and gates. No more attempts.")


if __name__=='__main__':
    data=definitions()
    if sys.argv[1]=='lock':
        with FILE.open('x') as f: json.dump(data,f,indent=2)
        with FILE.with_suffix('.lock').open('x') as f: print(sha(data),file=f)
    else:
        if data!=json.loads(FILE.read_text()) or sha(data)!=FILE.with_suffix('.lock').read_text().strip():
            raise ValueError("drift")
        with (OUT/'isolated.jsonl').open('x') as stream:
            for f in data['cases']:
                row=run(f)
                print(json.dumps(row,allow_nan=False),file=stream,flush=True)
                print(row['id'],row['status'],row['reason'],row['witness'].get('sample'),row['witness'].get('geometric_mm'))
