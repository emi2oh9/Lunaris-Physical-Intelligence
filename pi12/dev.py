from pi12.trace import DEV,OUT
from pi12.trial import run,ProcessPoolExecutor,json

if __name__=='__main__':
    with ProcessPoolExecutor(5) as pool:
        rows=list(pool.map(run,[(dict(group='development',config=r['config']),m) for r in DEV
                                for m in ('strict','kv12','ramp240','ramp300','stage','staged-v1')]))
    (OUT/'development.json').write_text(json.dumps(rows))
    for r in rows:
        print(r['mode'],r['peak'],r['outcome'])
