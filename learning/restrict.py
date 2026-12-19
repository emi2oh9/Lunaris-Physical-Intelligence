"""Parent-side macOS worker launcher. No evaluation input on the worker command line."""
from pathlib import Path
import subprocess,sys,os,json

ROOT=Path(__file__).resolve().parents[1]
LIB=Path.home()/'Library/Python/3.9/lib/python/site-packages'
DEST=ROOT/'results/pi20'


def profile(role):
    if role not in ('train','validation','infer'):
        raise ValueError(role)
    readable=[ROOT/'learning',LIB,ROOT/'results/pi21/train']
    if role!='infer':
        readable.append(DEST/role)
    exemptions=' '.join('(require-not (subpath '+json.dumps(str(p))+'))' for p in readable)
    return f"""(version 1)
(allow default)
(deny network*)
(deny file-read* (require-all (subpath "/Users") {exemptions}))
(deny file-write* (require-not (subpath "{ROOT}/results/pi21/{role}")))
"""


def launch(role,task,*args):
    module={'probe':'probe','fit':'fit','evaluate':'fit','stats':'stats','smoke':'fit'}[task]
    code=f"import sys;sys.path[:0]=[{str(ROOT/'learning')!r},{str(LIB)!r}];import {module};{module}.main()"
    cmd=['/usr/bin/sandbox-exec','-p',profile(role),'/usr/bin/python3','-B','-I','-c',code,role,task,*args]
    subprocess.run(cmd,cwd='/',env={'PATH':'/usr/bin:/bin','HOME':'/var/empty','OMP_NUM_THREADS':'4'},check=True)


if __name__=='__main__':
    launch(*sys.argv[1:])
