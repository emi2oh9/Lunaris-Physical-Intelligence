import json
from dataclasses import asdict
from simulation.source import ROOT,digest
from pilot.design import sha
from pi12.lock import lock
from qualification.controlled import Scenario,sample

OUT=ROOT/'results/pi121'
FILE=ROOT/'configs/pi121.json'
FILES=['safety/guard.py','qualification/controlled.py','qualification/schema.py','qualification/replay.py',
       'evaluation/score.py','environments/transfer.py','pi12/control.py','pi121/protocol.py']


def hashes():
    return {name:digest(ROOT/name) for name in FILES}


def protocol():
    lock()
    d=json.loads(FILE.read_text())
    if sha(d)!=FILE.with_suffix('.lock').read_text().strip() or hashes()!=d['hashes']:
        raise ValueError("protocol drift")
    return d


if __name__=='__main__':
    faults=[]
    def add(name,expected,kind,value,j=20):
        faults.append(dict(id=name,expected=expected,kind=kind,value=value,tick=j,
                           config=asdict(Scenario(710000+len(faults)))))
    for name,v in [('nan','NaN'),('infinity','Infinity')]:
        add(name,'nonfinite','command',v)
    add('slew','slew','command',.01)
    add('range','range','command',3)
    for name,reason,v in [('jaw','velocity',-.061),('joint','velocity',1.6),
                          ('position','position',1.93),('workspace','workspace',.26)]:
        add(name,reason,'integrated_state',v)
    add('jaw_persistent','velocity','integrated_state',-.09)
    add('contact','contact','before_step',[.1362,-.1384,.0498])
    add('loss','retention','before_step',[.15,0,.115],1381)
    add('clearance','clearance','before_step',[.15,0,.025],11151)
    add('stale','Invalid schema at 20','observation',-.002)
    add('bad_sensor','Invalid schema at 20','observation','NaN')
    cases=[]
    for k,g in enumerate(['nominal','operating','geometry']):
        for i in range(4):
            seed=720000+10*k+i
            c=sample(seed,dict(x=(-.4,.4),y=(-.4,.4)))
            if k:
                c=Scenario(seed,x=c.x,y=c.y,mu=[.3,.8][i%2],mass=[10,30][i//2],pan=(-1)**i*12,
                           od=32 if k==1 else [31.5,32.5][i%2])
            cases.append(dict(group=g,config=asdict(c)))
    for i in range(2):
        for mu in [.05,.1,.3,.8]:
            c=Scenario(730000+i,x=(-1)**i*.2,y=(-1)**i*.3,mass=30,mu=mu)
            cases.append(dict(group='sensitivity',config=asdict(c)))
    data=dict(version='PI121-v1',hashes=hashes(),faults=faults,cases=cases,
      rules="""One execution per case, one replacement per INVALID fixture only after separate lock.
No retry for missed detection, response failure or positive failure. Stop on hash drift. No threshold changes.
One-based 2 ms ticks. Commands before tick: NaN/Inf pan or +.01 slew or absolute 3 rad.
Reject before application. State overwrite after mj_step before check: jaw dq5, joint dq0,
position q0, workspace cup x. One tick except persistent jaw every attempt until stopped.
Before-step cup XYZ and zero twist: W intersection, unsupported carry or one-sample
3 mm floor clearance pulse. For pulse restore unperturbed branch after measurement,
require sampled minimum on injection tick and clearance rejection by tick 11160.
Output corruption: stale time or NaN encoder before schema validation.
All immediate state and schema cases must latch in same tick. Two subsequent steps must be
refused with identical simulation state. Independent numerical/contact witnesses required.
No occurrence = INVALID. Wrong reason or missing monitor = MISS. Wrong timing/latch = RESPONSE.
Direct boundary tests use inside adjacent float, equality inclusive, outside adjacent float and
material exceedance on both signs for velocity, position, slew, workspace and action bounds.
For clearance use scorer resolution .00001 mm, 5 and 10 mm minima. Time/norm tolerance 1e-10.
Test single and repeated violations, never debounce. All direct and integrated tests must pass.
All 12 fresh staged positives must pass R4.2 uninterrupted (2 mm, 3 deg, bilateral holds,
no unintended contact, clearance, solver or safety events). Sensitivity pairs share seeds
within each block to isolate friction. Descriptive only. No blind cases or full archive rerun.""")
    with FILE.open('x') as f: json.dump(data,f,indent=1)
    with FILE.with_suffix('.lock').open('x') as f: print(sha(data),file=f)
