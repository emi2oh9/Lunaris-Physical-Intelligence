"""Render recorded qpos by forward kinematics only. No policy or physics rollout."""
import json,gzip
from benchmark222.freeze import ROOT,OUT
from recovery.env import Skills,mj
from pi12.lock import lock


def scene(section,case):
    c=case['config']
    seed=c['seed']
    e=Skills(c,7)
    e._d=mj.MjData(e._m)
    data={'stations':{k:v.tolist() for k,v in e.site.items()}}
    for name in ['staged','P','corrective','neural']:
        f=OUT/section/f'{seed}-{name}.json'
        result=json.loads(f.read_text())
        with gzip.open(f.parent/result['trace']) as stream:
            trace=json.load(stream)
        frames=[]
        for i,v in enumerate(trace):
            if i%4 and i!=len(trace)-1:continue
            e._d.qpos[:]=v['q']
            mj.mj_forward(e._m,e._d)
            def pos(obj):return (1000*obj.xpos).round(3).tolist()
            frames.append([round(v['t']+.002*len(v['executed']),4),
                [pos(e._d.body(j)) for j in range(1,7)],
                [pos(e._d.geom(s+'Pad')) for s in ['left','right']],pos(e._d.body('cup')),
                v['request'],v['both'],[v['task']],v['raw'],v['goal'],v['q'][10:14]])
        data[name]=dict(frames=frames,success=result['success'],reason=result['reason'],
                        safety=result['safety'],errors=result['placement'])
    return data


if __name__=='__main__':
    cases=lock()['blind']
    scenes=[scene('blind',next(c for c in cases if c['config']['seed']==s)) for s in (610000,610515)]
    scenes.append(scene('development',json.loads((OUT/'development-v2.json').read_text())['cases'][14]))
    html=(ROOT/'learning/replay.html').read_text().replace('PI-2.2<','PI-2.2.2<')
    html=html[:html.index('<h1>')]+'''<h1>Four controllers on the same transfer</h1>
<p>MuJoCo · recorded poses at 40 ms intervals · schematic geometry. Green marks the current goal.
The neural servo receives programmed goals. All panels freeze at their own recorded outcome.</p>
<select id="scene" aria-label="Matched case"><option>610000 · nominal</option>
<option>610515 · stress / P timeout</option><option>440014 · development / staged placement miss</option></select>
'''+html[html.index('<main>'):]
    html=html.replace('The final neural request does not imply a successful grasp or transfer.',
        'Raw XYZ and half-gap commands are dimensionless. Final errors are shown in mm.').replace(
        "document.querySelector('select')","document.querySelector('nav select')")
    html=html.replace('const data=__REPLAY__,', 'const scenes='+json.dumps(scenes,separators=(',',':'))+';let data,')
    html=html.replace('let out=div',"""disc(frames[i][8],5,'#8de1d0')
 let out=div""").replace("names.filter(n=>['R','D','W','O'].includes(n)).join(' ')","names[0]")
    html=html.replace("cup.map(v=>v.toFixed(1)).join('  ')",r"""cup.map(v=>v.toFixed(1)).join('  ')
 + '\nCup wxyz  '+frames[i][9].map(v=>v.toFixed(5)).join(' ')
 + '\n'+names[0]+' · goal mm '+frames[i][8].map(v=>v.toFixed(2)).join(' ')
 + '\n'+(frames[i][7]?'Raw XYZ/gap  '+frames[i][7].map(v=>v.toFixed(4)).join(' '):'Scheduled joint targets')
 + '\nSafety · '+(end?(tr.safety?'terminated':'no intervention'):'monitoring')
 + '\nFinal errors · '+Object.entries(tr.errors).map(([k,v])=>k+' '+v.toFixed(3)).join('  ')""")
    html=html[:html.index('let draw=')]+"""let draw,limit
const picker=document.querySelector('#scene')
function load(){
 data=scenes[picker.selectedIndex];main.innerHTML='';t=0
 draw=[panel('staged','Staged-v1 · scheduled'),panel('P','Proportional feedback'),
 panel('corrective','Corrective expert'),panel('neural','Lunaris-PI-v0.2-S · neural feedback')]
 limit=Math.max(...['staged','P','corrective','neural'].map(k=>data[k].frames.at(-1)[0]))
 slider.max=limit;show()
}
picker.onchange=()=>{playing=true;load()}
load()
"""+html[html.index('function show()'):].replace('22.32','limit')
    (OUT/'replay.html').write_text(html)
