"""Restricted data-only worker smoke check. No evaluation or learning entry point."""
import json
import subprocess
import sys
from simulation.source import ROOT


def profile():
    # Restrict local user files and network in a trusted fixed child.
    return """(version 1)
(allow default)
(deny network*)
(deny file-write*)
(deny file-read* (subpath "/Users") (subpath "/private/tmp") (subpath "/Volumes"))
"""


def probe():
    worker="""import json,sys
data=json.load(sys.stdin)
if data!=[1,2,3]: raise ValueError('input')
for name in sys.argv[1:]:
    try:
        with open(name,'rb'): pass
    except PermissionError:
        continue
    raise RuntimeError('workspace exposed')
print('isolated')
"""
    files=[ROOT/'configs/pi12.json',ROOT/'results/pi11/audit.json',ROOT/'datasets/pi11/manifest.json']
    if not all(p.is_file() for p in files):
        raise RuntimeError("missing probe file")
    return subprocess.run(['/usr/bin/sandbox-exec','-p',profile(),sys._base_executable,
                           '-I','-S','-B','-c',worker,*files],input=json.dumps([1,2,3]),
                          text=True,capture_output=True,cwd='/',env={'PATH':'/usr/bin:/bin'},
                          timeout=10,check=True).stdout.strip()


if __name__=='__main__':
    try:
        print(probe())
    except subprocess.CalledProcessError as error:
        print(error.returncode,error.stderr)
        raise SystemExit(1)
