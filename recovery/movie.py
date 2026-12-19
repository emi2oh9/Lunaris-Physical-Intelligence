import gzip,json
from recovery.design import ROOT,OUT
from recovery.env import Skills,mj


def replay(path):
    d=json.load(gzip.open(path))
    e=Skills(d['config'],d['summary']['skill'])
    e.reset()
    frames=[]
    for i,v in enumerate(d['trace']):
        if i%2 and i!=len(d['trace'])-1:continue
        e._d.qpos[:]=v['q']
        mj.mj_forward(e._m,e._d)
        def xyz(obj):return (1000*obj.xpos).round(3).tolist()
        frames.append([round(v['t']+len(v['executed'])*.002,3),[xyz(e._d.body(j)) for j in range(1,7)],
                       [xyz(e._d.geom(s+'Pad')) for s in ['left','right']],xyz(e._d.body('cup')),
                       v['parameterized'],v['both'],[v['task']],v['raw'],v['goal']])
    return dict(frames=frames,success=d['summary']['reason']=='PASS',reason=d['summary']['reason'])


if __name__=='__main__':
    old=(ROOT/'results/pi22/replay.html').read_text()
    data=json.JSONDecoder().raw_decode(old.split('const data=')[1])[0]
    skill=max(int(p.stem.split('-')[1]) for p in OUT.glob('gate-*.json'))
    gate=json.loads((OUT/f'gate-{skill}.json').read_text())
    for key,controller in [('feedback','expert'),('new',gate['policy'])]:
        p=sorted(OUT.glob(f'dev-{skill}-{controller}-*.gz'))[0]
        data[key]=replay(p)
    html=(ROOT/'learning/replay.html').read_text()
    duration=max(v['frames'][-1][0] for k,v in data.items() if k!='stations')
    html=html.replace('22.32',str(duration)).replace('__REPLAY__',json.dumps(data,separators=(',',':')))
    html=html.replace('PI-2.2<','PI-2.2.1<').replace('One transfer task, two controllers','From imitation to goal feedback')
    html=html.replace('Validation 200175 · MuJoCo simulation · Measured joint poses, schematic geometry. The learned arm freezes at the safety stop.',
       f'Top pair · historical validation 200175. Bottom pair · C{skill} development {930000+skill*100}. Distinct initial conditions. MuJoCo poses with schematic geometry. Each panel stops at its recorded outcome.')
    html=html.replace("panel('history','Lunaris-PI-v0.1-S · history MLP')","panel('history','v0.1-S · independent'),panel('feedback','Corrective feedback · expert'),panel('new','v0.2-S · neural servo + task sequencer')")
    html=html.replace('PASS · output seated','PASS · task complete').replace("names.filter(n=>['R','D','W','O'].includes(n)).join(' ')","names.join(' ')")
    html=html.replace("let out=div", """if(frames[i][8]){let g=frames[i][8];disc(g,5,'#82f6e0')}
 let out=div""")
    html=html.replace("cup.map(v=>v.toFixed(1)).join('  ')","""cup.map(v=>v.toFixed(1)).join('  ')+(frames[i][7]?'\\n'+names[0]+' · raw XYZ/gap  '+frames[i][7].map(v=>v.toFixed(2)).join(' '):'')""")
    note='DAgger screens (before → after) · '+', '.join(f'C{k} 3/3 → 3/3' for k in range(1,6))
    html=html.replace('</nav>',f'</nav><p>{note}. No demonstrated incremental gain. Green dots indicate current goals. The lower neural run uses programmed task sequencing and no expert command fallback.</p>')
    (OUT/'replay.html').write_text(html)
