import math,json
from collections import Counter,defaultdict
from benchmark222.freeze import OUT,ROOT,digest,put
import numpy as np


def interval(k,n):
    z=1.959964
    d=1+z*z/n
    p=k/n
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [max(0,(p+z*z/(2*n)-h)/d),min(1,(p+z*z/(2*n)+h)/d)]


def measure(rows):
    good=[r for r in rows if r['success']]
    def avg(f,group=good):
        return float(np.mean([f(r) for r in group])) if group else None
    return dict(n=len(rows),passes=len(good),ci=interval(len(good),len(rows)),
        outcomes=Counter(r['reason'] for r in rows),stops=sum(r['safety'] for r in rows),
        mean_worst_mm=avg(lambda r:r['max_error']),worst_mm=max((r['max_error'] for r in good),default=None),
        station_mm={s:max((r['placement'][s] for r in good),default=None) for s in 'DWO'},
        seconds=avg(lambda r:r['sim_s']),alignment_mm=avg(lambda r:max(r['alignment'].values())),
        acceleration=avg(lambda r:r['smooth']),overshoot_mm=avg(lambda r:r['overshoot']),
        compute_us=avg(lambda r:r['inference_ms'][0]*1000,rows),
        worst_p95_us=max(r['inference_ms'][1]*1000 for r in rows),
        peak_jaw=max(r['peak_jaw'] for r in rows),tilt=max(r['peak_tilt'] for r in rows),
        clearance=min(r['clearance'] for r in rows),clearance_violations=sum(r['clearance_violation'] for r in rows),
        contacts=sum(r['unexpected'] for r in rows),carry_ticks=sum(r['carry_ticks'] for r in good),
        wall=avg(lambda r:r['wall_s'],rows),pushes=sum(bool(r['push_tick']) for r in rows))


def compare(a,b):
    pairs=[(r,b[i]) for i,r in a.items() if i in b]
    wins=sum(r['success'] and not t['success'] for r,t in pairs)
    losses=sum(t['success'] and not r['success'] for r,t in pairs)
    n=wins+losses
    p=min(1.,2*sum(math.comb(n,k) for k in range(min(wins,losses)+1))/2**n)
    good=[(r,t) for r,t in pairs if r['success'] and t['success']]
    delta={k:float(np.mean([r[k]-t[k] for r,t in good])) for k in
           ['max_error','sim_s','smooth','peak_jaw','overshoot']} if good else {}
    return dict(pairs=len(pairs),wins=wins,losses=losses,exact_p=p,both_pass=len(good),delta=delta)


def audit(section,plan):
    folder=OUT/section
    rows=list(map(json.loads,(folder/'ledger.jsonl').read_text().splitlines()))
    expected=[(c,n) for c in plan['cases'] for n in plan['names'] if n not in c.get('omit',[])]
    if len(rows)!=len(expected):raise ValueError('length')
    start={}
    groups=defaultdict(lambda:defaultdict(dict))
    for (c,n),r in zip(expected,rows):
        i=c['config']['seed']
        if (r['name'],r['seed'],r['group'])!=(n,i,c['group']):raise ValueError(i)
        if r!=json.loads((folder/f'{i}-{n}.json').read_text()) or digest(folder/r['trace'])!=r['sha256']:
            raise ValueError('integrity')
        if start.setdefault(i,r['initial'])!=r['initial']:raise ValueError('initial mismatch')
        if r['success'] and (set(r['placement'])!=set('DWO') or r['max_error']>2 or r['peak_jaw']>.06
                or r['peak_tilt']>3 or r['clearance']<5 or r['carry_ticks']<=0 or not r['grasp'] or not r['lift']):
            raise ValueError('invalid success')
        groups[c['group']][n][i]=r
    summary={g:{n:measure(list(v.values())) for n,v in matches.items()} for g,matches in groups.items()}
    comparisons={g:{n:compare(matches['neural'],v) for n,v in matches.items() if n!='neural'}
                 for g,matches in groups.items()}
    safe=all(r['blocked'] and r['overrides']==0 for r in rows)
    if section=='development':
        a=summary['ordinary']['neural']
        passed=safe and a['passes']>=11 and not a['stops']
    else:
        a=summary['nominal']['neural']
        passed=safe and all(summary[g]['neural']['passes']>=k for g,k in plan['targets'].items()) and not (
            a['stops'] or a['contacts'] or a['clearance_violations']) and a['worst_mm']<=2
    return dict(episodes=len(rows),passed=passed,post_stop_and_override=safe,groups=summary,
                comparisons=comparisons,worker_seconds=sum(r['wall_s'] for r in rows),
                ledger=digest(folder/'ledger.jsonl'))
