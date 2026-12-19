"""Supplementary lateral offset sweep. No effect on locked primary gate."""
from dataclasses import asdict
from pilot.fresh import Scenario,test_case,OUT,json,ProcessPoolExecutor

if __name__=='__main__':
    cases=[dict(group='lateral',config=asdict(Scenario(850000+i,
           y=(-1)**i*(.25+.05*(i//2)),od=32.5,mass=30,mu=.8))) for i in range(20)]
    with ProcessPoolExecutor(5) as pool:
        rows=list(pool.map(test_case,[(c,m) for c in cases for m in ('strict','experimental')]))
    (OUT/'pi11/lateral.json').write_text(json.dumps(rows,allow_nan=False))
