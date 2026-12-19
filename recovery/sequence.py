import subprocess
from recovery.run import *


def fit(k,it):
    subprocess.run(['/usr/bin/python3','-B','-m','recovery.train',str(k),str(it)],check=True)


def stats(rows):
    return sum(x['reason']=='PASS' for x in rows)


def gate(k):
    if k>1:
        previous=json.loads((OUT/f'gate-{k-1}.json').read_text())
        if not previous['passed']:raise RuntimeError('previous gate')
    if k>1:
        q=batch('expert',k,'expert')
        if stats(q)!=5:raise RuntimeError('expert qualification')
        pilot=batch('pilot',k,'expert',count=6 if k==7 else 24)
        if stats(pilot)<len(pilot)*.9:raise RuntimeError('pilot quality')
        fit(k,0)
    scores={}
    for kind in ('goal','absolute','gru'):
        name=f'{kind}-{k}-0'
        scores[name]=stats(batch('screen',k,name))
    if k<=5:
        batch('dagger',k,f'goal-{k}-0')
        fit(k,1)
        name=f'goal-{k}-1'
        scores[name]=stats(batch('screen',k,name))
    best=max(scores,key=lambda n:(scores[n],n.startswith('goal'),n.endswith('1')))
    if scores[best]<3:raise RuntimeError('screen')
    rows=batch('dev',k,best)
    success=stats(rows)
    ok=success>=(19 if k==1 else 18) and not any(x['reason'].startswith(('contact','clearance')) for x in rows if k==7)
    (OUT/f'gate-{k}.json').write_text(json.dumps(dict(skill=k,policy=best,screen=scores,success=success,passed=ok)))
    if not ok:raise RuntimeError('development gate')
    batch('dev',k,'expert')
    batch('dev',k,'hold')


if __name__=='__main__':
    for k in map(int,sys.argv[1:]):gate(k)
