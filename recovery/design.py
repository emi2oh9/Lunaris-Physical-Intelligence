from simulation.source import ROOT
from pilot.design import sha
import json,numpy as np
OUT=ROOT/'results/pi221'
DATA=ROOT/'datasets/pi221'
MODEL=ROOT/'models/Lunaris-PI-v0.2-S'
FILE=ROOT/'configs/recovery.json'


def case(seed):
    r=np.random.default_rng(seed)
    u=r.uniform
    return dict(seed=seed,x=u(-.5,.5),y=u(-.5,.5),yaw=u(-4,4),od=u(32,32.45),mass=u(12,26),
                mu=u(.45,.8),response=u(.98,1.02),ox=u(-.55,.55),oy=u(-.55,.55),
                noise=u(0,.025),arm=u(-6,6,3).tolist(),reach=u(-9,9,3).tolist())


def locked():
    d=json.loads(FILE.read_text())
    if sha(d)!=FILE.with_suffix('.lock').read_text().strip():raise ValueError('changed cohort')
    return d


if __name__=='__main__':
    d={name:{str(skill):[case(910000+i*10000+skill*100+j) for j in range(n)]
             for skill in range(1,8)}
       for i,(name,n) in enumerate([('expert',5),('pilot',24),('dev',20),('dagger',5),('screen',3)])}
    d['protocol']="""Independent artificial starts C1 approach at 120 mm to random elevated goal within 1 mm;
C2 open aligned over cup at 50 mm within 0.65 mm; C3 bilateral grasp stable >=100 ms;
C4 retained lift to 120 mm; C5 retained transport from W to randomized output above 120 mm;
C6 lower and release on O within 2 mm; C7 R-D-W-O through state-triggered station goals,
three bilateral carries, positive force, each supported checkpoint within 2 mm, no safety event.
C4-6 use declared setup, excluded from autonomous credit. Staged reference is historical,
not random-goal capable. Compare feedback expert and hold; 20 fixed dev per skill per selected policy.
Require 19/20 C1, 18/20 other skills, zero unauthorized post-stop steps, no C7 unintended contacts
or clearance violations. No development retries. Gate each skill before next. Expert must pass all five
qualification starts per stage before pilot labels. At most 24 pilot starts per isolated skill and 6 complete.
One DAgger round per isolated skill for first five skills (5 rollouts each), screen on separate seeds;
aggregate only expert-qualified actions, no exposure to dev during fitting. Use fixed CPU seeds.
Compare MLP absolute, goal MLP and GRU, prefer simple goal policy when tied. Additional chunking
only if screen inadequate. Stop at first failed curriculum gate. No blind evaluation."""
    with FILE.open('x') as f:json.dump(d,f,indent=1)
    with FILE.with_suffix('.lock').open('x') as f:print(sha(d),file=f)
