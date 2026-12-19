"""Read-only allocation checks. No production writer."""
from collections import Counter
import shutil
from pilot.design import load,sha
from pi12.lock import lock,ROOT

VERSION='PI13-staged-v1-strict-500'
RESERVE=20*1024**3
CAP=12*1024**3


def allocation():
    old=load()['rows']
    protocol=lock()
    fresh=protocol['campaign']
    blind=protocol['blind']
    seeds=[r['config']['seed'] for r in old+fresh+blind]
    if len(set(seeds))!=len(seeds):
        raise ValueError('seed overlap')
    pilot_groups={r['group'] for r in old if r['pilot']}
    remaining=[r for r in old if not r['pilot']]
    if pilot_groups.intersection(r['group'] for r in remaining):
        raise ValueError('pilot group overlap')
    if len({sha(r['config']) for r in remaining})!=len(remaining):
        raise ValueError('duplicate scenario')
    return Counter(r['split'] for r in remaining)


def capacity():
    return shutil.disk_usage(ROOT).free>=RESERVE+CAP


if __name__=='__main__':
    print(allocation(),capacity())
