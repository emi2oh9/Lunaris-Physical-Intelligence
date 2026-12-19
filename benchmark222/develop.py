from benchmark222.freeze import *
from benchmark222.run import campaign
from qualification.controlled import Scenario
from dataclasses import asdict


def design():
    cases=[]
    for j in range(24):
        seed=440000+j
        r=np.random.default_rng(seed)
        u=r.uniform
        c=asdict(Scenario(seed,x=u(-.5,.5),y=u(-.5,.5),yaw=u(-4,4),ox=u(-.55,.55),oy=u(-.55,.55),
                          od=u(32,32.45),mass=u(12,26),mu=u(.45,.8),pan=u(-12,12),bias=u(-.15,.15),response=u(.98,1.02)))
        c.update(arm=[0.,0.,0.],noise=u(0,.025),delay=0,push=0.,encoder_sd=u(0,.0005))
        group='ordinary'
        omit=[]
        if j>=12:
            group=['arm','geometry','sensing','dynamics','push','combined'][(j-12)//2]
            sign=1 if j%2 else -1
            if group in ('arm','combined'):
                c.update(arm=[12*sign,-10*sign,8*sign])
            if group in ('geometry','combined'):
                c.update(x=1.2*sign,y=-.9*sign,yaw=13*sign,od=32.8,ox=2*sign,oy=-2*sign)
            if group in ('sensing','combined'):
                c.update(noise=.18,delay=3 if j%2 else 6)
            if group in ('dynamics','combined'):
                c.update(mass=30,mu=.05 if j%2 else .15,response=1+.09*sign)
            if group in ('push','combined'):c['push']=.04*sign
            if group in ('arm','combined','sensing'):omit=['staged']
        cases.append(dict(group=group,config=c,omit=omit))
    return cases


if __name__=='__main__':
    check()
    file=OUT/'development.json'
    if sys.argv[1]=='lock':
        put(file,dict(files=hashes(['benchmark222/'+k+'.py' for k in ['freeze','develop','run','worker','ablate']]+
            ['results/pi222/no-aggregation/goal-7-0.npz']),cases=design(),names=['P','PD','corrective','hold','staged','neural','pilot'],
            rules="""Each case once per listed controller excluding omitted staged cases. First 12 ordinary matched;
other pairs stress only. PD finite difference on observed position. Disturbance changes free cup world x velocity
once at carry sample 101. Delay measured in 10 ms decisions. C7 original guards and 2 mm checkpoints.
Robustness PASS requires >=11/12 ordinary, no safety stops on ordinary, and no unsafe continuation anywhere;
report stress separately. No condition tuning. Paired completed metrics descriptive. Benefit requires significant
paired ordinary completion advantage over both P and PD (two-sided exact McNemar .05) without safety loss.
Ablation is matched fixed updates and seed, removing all DAgger examples. No retraining of selected weights.
Only baseline staged-v1 follows the old trajectory; omit when starts or sensor interface are incompatible."""))
    else:
        d=checked(file)
        campaign('development',d['cases'],d['names'])
