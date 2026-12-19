from collections import Counter
import gzip,sys
from benchmark222.freeze import *
from benchmark222.stats import audit
from benchmark222.run import campaign

PROTO=OUT/'protocol.json'


def development():
    d=checked(OUT/'development-v2.json')
    check()
    previous=list((OUT/'interrupted').glob('*.gz'))
    assert len(previous)==18 and all(gzip.open(f).read()==gzip.open(OUT/'development'/f.name).read() for f in previous)
    result=audit('development',d)
    print(result['passed'],result['episodes'])
    for g,v in result['groups'].items():
        print(g,{n:z['outcomes'] for n,z in v.items()})
    put(OUT/'development-summary.json',result)


def preregister():
    check()
    checked(OUT/'development-v2.json')
    pre=json.loads((OUT/'development-summary.json').read_text())
    assert pre['passed'] and pre['episodes']==162
    assert pre['ledger']==digest(OUT/'development/ledger.jsonl')
    assert not (OUT/'blind').exists()
    names=['neural','P','PD','corrective','staged']
    files=['benchmark222/'+s+'.py' for s in ['run','freeze','response','stats','worker','protocol']]
    files+=['results/pi222/'+s for s in ['candidate.json','development-v2.json','response.json','development-summary.json']]
    put(PROTO,dict(files=hashes(files),lock=(ROOT/'configs/pi12.lock').read_text().strip(),
        targets={'nominal':19,'object':18,'target':18,'geometry':16},names=names,
        rules="""Once only. All six locked groups of 20, five controllers each, no training, selection, tuning or retries.
Use the original case as-is. Missing arm perturbation means zero, missing push and lag mean none.
R4.2 survey residual is applied at the pan interface before the strict check. Original noisy encoder channel
in radians is generated separately. Exact simulator pad midpoint remains privileged, no conversion to mm noise.
Full C7 success requires gated R-D-W-O under the original 2 mm threshold for all releases, no terminal fault.
Nominal zero unintended contacts, clearance violations and safety stops. No unauthorized post-stop actions
or expert override in any group. All detected faults must terminate. Combined and OOD descriptive only.
Report Wilson 95% intervals, paired exact McNemar p and conditional paired deltas, no superiority claim
without significant advantage vs both P and PD on ordinary development at .05 with no safety loss.
Peak tilt degrees and absolute jaw velocity m/s. Alignment = maximum 3D TCP-to-cup distance on entry
to each close, retained ticks require bilateral positive pad forces without support. Max Euclidean placement
error over D,W,O. Smoothness = per-coordinate RMS second differences of pad midpoint at 10 ms in m/s².
Overshoot = maximum signed travel beyond a subgoal along the initial approach direction, lower bounded by zero.
Report latency per decision and episode wall times, conditional success metrics. Catch safety events separately
from timeouts. Trace and event hashes verified against ledger. Mark original cases disclosed upon opening.
No claim about distribution-free industrial performance or physical safety."""))
    print(digest(PROTO))


def open_once():
    from pi12.lock import lock
    check()
    plan=checked(PROTO)
    if (OUT/'opened.json').exists():raise RuntimeError('already disclosed')
    put(OUT/'opened.json',dict(protocol=digest(PROTO),status='disclosed; retired from selection'))
    original=lock()
    from pilot.design import sha
    assert sha(original)==plan['lock']
    cases=original['blind']
    assert Counter(c['group'] for c in cases)==dict.fromkeys(['nominal','object','target','geometry','combined','ood'],20)
    assert len(set(c['config']['seed'] for c in cases))==120
    overlap=set(c['config']['seed'] for c in cases)
    from recovery.design import locked
    old=locked()
    assert not overlap.intersection(x['seed'] for k,v in old.items() if k!='protocol' for group in v.values() for x in group)
    assert not overlap.intersection(c['config']['seed'] for c in checked(OUT/'development-v2.json')['cases'])
    assert all(c['config']['pan']==c['config']['bias']==0 or c['group'] in ('combined','ood') for c in cases)
    put(OUT/'disclosure.json',dict(source=digest(ROOT/'configs/pi12.json'),protocol=digest(PROTO),
                                   per_case=[sha(c) for c in cases],n=len(cases)))
    campaign('blind',cases,plan['names'])
    plan['cases']=cases
    result=audit('blind',plan)
    put(OUT/'blind-summary.json',result)
    print(result['passed'],result['episodes'])


if __name__=='__main__':
    {'development':development,'lock':preregister,'open':open_once}[sys.argv[1]]()
