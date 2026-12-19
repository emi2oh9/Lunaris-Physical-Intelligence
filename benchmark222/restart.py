from benchmark222.freeze import *
from benchmark222.run import campaign
path=OUT/'development.json'
amended=OUT/'development-v2.json'
if sys.argv[1]=='lock':
    d=json.loads(path.read_text())
    assert digest(path)==path.with_suffix('.sha256').read_text().strip()
    assert d['files']['benchmark222/run.py']==digest(OUT/'run-initial.py')
    d['files']=hashes(list(d['files'])+['benchmark222/restart.py'])
    d['amendment']='Infrastructure restart only. Staged encoder SD field corrected; durable per-job result added. Compare all surviving trajectories, count one run per ID.'
    put(amended,d)
else:
    d=checked(amended)
    campaign('development',d['cases'],d['names'])
