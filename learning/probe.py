import sys
from pathlib import Path
import numpy as np
import torch
ROOT=Path(__file__).resolve().parents[1]


def verify(role):
    forbidden=['configs/pi12.json','configs/pi11.json','simulation/controller.py','results/pi12/archive.jsonl',
               'datasets/PI13-staged-v1-strict-500/manifest.json','datasets/pi11/manifest.json',
               'results/pi121/cases.jsonl','pi12/control.py']
    for name in ('train','validation'):
        if role!=name:
            forbidden.append('results/pi20/'+name)
    for name in forbidden:
        try:
            (ROOT/name).stat()
        except PermissionError:
            continue
        raise RuntimeError('isolation failure '+name)
    if role!='infer':
        assert (ROOT/'results/pi20'/role).is_dir()
    return len(forbidden)


def main():
    role=sys.argv[1]
    print(role,verify(role),sys.version,torch.__version__,np.__version__,torch.backends.mps.is_available(),
          torch.mm(torch.ones(2,2),torch.eye(2)).sum().item())
