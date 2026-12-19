import json
from dataclasses import asdict
from simulation.source import ROOT,digest
from qualification.controlled import sample
from pilot.design import sha
from qualification.model import schedule

FILE=ROOT/'configs/pi12.json'
CODE=['control.py','trial.py','campaign.py']


def lock():
    data=json.loads(FILE.read_text())
    if sha(data)!=FILE.with_suffix('.lock').read_text().strip() or data['code']!=code():
        raise ValueError("changed protocol")
    return data


def code():
    return {k:digest(ROOT/'pi12'/k) for k in CODE}


if __name__=='__main__':
    base=dict(x=(-.5,.5),y=(-.5,.5))
    wide=dict(base,ox=(-.35,.65),oy=(-.4,.4),mass=(10,30),mu=(.35,.8),pan=(-12,12),
              bias=(-.15,.15),noise=(0,.0005),response=(.97,1.03),od=(32,32.5),yaw=(-4,4))
    groups=[('discovery',12,dict(wide,y=(-.44,-.32),od=(32,32.12))),
            ('nominal',8,base),('operating',8,wide),('qualification',24,wide),
            ('boundary',8,dict(wide,od=(32.45,32.5),mu=(.3,.35))),
            ('negative',4,dict(base,bias=(2.8,3))),('stress',4,dict(base,mu=(.05,.051),mass=(29,30)))]
    blind=[('nominal',base),('object',dict(base,x=(.7,1.1))),('target',dict(base,ox=(.8,1.3))),
           ('geometry',dict(base,od=(32.55,32.8))),('combined',dict(wide,x=(.7,1),od=(32.6,32.9))),
           ('ood',dict(wide,mu=(.1,.2),yaw=(10,15)))]
    def rows(groups,start):
        return [dict(group=g,config=asdict(sample(start+j*100+i,ranges)))
                for j,(g,n,ranges) in enumerate(groups) for i in range(n)]
    data=dict(code=code(),development=[100051,100052],campaign=rows(groups,510000),
              blind=rows([(g,20,r) for g,r in blind],610000),archive=list(schedule()),
              modes=['strict','experimental','staged-v1'],
              gate="""One run per 68x3 fresh cells and 206 staged archive cells. No retries except interrupted jobs.
Stop on numerical or integrity errors. Complete all planned comparisons despite task failure. No tuning.
Path A requires strict staged-v1 uninterrupted R4.2 PASS (2 mm, 3 degrees, all retention/contact/clearance gates)
on all 48 nominal/operating/qualification/boundary and 201 archive positives. All eight fresh negatives and
five archive failures must remain unsuccessful. Discovery is separate stress, any loss vs strict blocks.
Path B screen requires >=10 clean experimental recoveries on distinct fresh nonnegative strict velocity stops,
no other guard issues, clean R4.2 metrics, <=2 permitted ticks and all negatives rejected. Never change policy limits.
No blind runs. Preserve strict .06. Exact labels and 1e-10 s time tolerance.""")
    with FILE.open('x') as f: json.dump(data,f,indent=1)
    with FILE.with_suffix('.lock').open('x') as f: print(sha(data),file=f)
