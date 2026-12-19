"""Post hoc review restricted to training stops. No reassignment of outcomes."""
import json
from pilot.run import BASE,ROOT
from pilot.fresh import test_case

if __name__=='__main__':
    rows=[]
    for f in sorted((BASE/'train').glob('*/meta.json')):
        meta=json.loads(f.read_text())
        if meta['events']:
            case=dict(group="posthoc",config=meta['config'])
            for mode in ('strict','experimental'):
                rows.append(test_case((case,mode)))
    (ROOT/'results/pi11/posthoc.json').write_text(json.dumps(rows))
    for r in rows:
        print(r['config']['seed'],r['mode'],r['peak'],r['accepted_transients'],r['outcome'])
