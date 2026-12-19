"""Direct tests bracketing the nearest representable acceptable quaternion norm."""
import math,json
from qualification.controlled import Controlled,Scenario
from qualification.schema import validate
from qualification.replay import LIMITS
from pi121.protocol import OUT


def run():
    env=Controlled(Scenario(740000))
    obs,_=env.reset()
    results=[]
    for sign in [-1,1]:
        edge=1+sign*1e-10
        while abs(edge-1)>1e-10:
            edge=math.nextafter(edge,1.)
        outside=math.nextafter(edge,1+sign*.5)
        for n in [math.nextafter(edge,1.),edge,outside,edge,1+sign*.01,outside,outside]:
            obs['sensor']['target'][3]=n
            try:
                validate(obs,env._previous,0,LIMITS,env._m.ngeom)
                ok=True
            except ValueError:
                ok=False
            results.append(dict(norm=n,accepted=ok,passed=ok==(abs(n-1)<=1e-10)))
    return results


if __name__=='__main__':
    with (OUT/'norm.json').open('x') as f:
        json.dump(run(),f)
