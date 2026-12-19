import gzip,json
import numpy as np
from simulation.source import ROOT
from learning.infer import Policy
from learning.features import project,history
from pi12.control import shape
from qualification.controlled import Controlled,Scenario,reference
from pilot.design import load

out=ROOT/'results/pi221'
old=ROOT/'results/pi22'


def audit():
    rows=[]
    configs={r['config']['seed']:r['config'] for r in load()['rows']}
    for source in ['development','robust']:
        for r in map(json.loads,(old/(source+'.jsonl')).read_text().splitlines()):
            key=r['model']
            if key not in ('history','state','window'): continue
            seed=r['seed']
            c=configs[seed]
            frames=json.load(gzip.open(old/(r['name']+'.gz')))
            baseline=json.load(gzip.open(old/f'expert-{seed}-{int(r["perturb"])}.gz'))
            ref={round(x['t']*500):x for x in baseline}
            common=[x for x in frames if round(x['t']*500) in ref and x['executed'] is not None]
            err=np.array([np.array(x['action'])-ref[round(x['t']*500)]['action'] for x in common])
            track=np.array([np.array(x['q'][:7])-ref[round(x['t']*500)]['q'][:7] for x in common])
            def divergence(e):
                return next((round(x['t']*500) for x,y in zip(common,e)
                             if max(abs(y[:5]))>.001 or max(abs(y[5:]))>.0001),None)
            env=Controlled(Scenario(**c))
            obs,_=env.reset()
            original=np.load(ROOT/f'results/pi20/validation/{seed}.npy')
            s=Policy(key).s
            peak=np.zeros(7)
            max_shift=0.
            prev=env._previous.copy()
            first=np.array(frames[0]['goal'])
            prior=prev.copy()
            policy=Policy(key)
            initial=policy.predict(project(obs,c))
            if source=='development':
                np.testing.assert_allclose(initial,first,atol=1e-8)
            # Replay only previously issued ramps, never advance after terminal.
            for j in range(r['steps']):
                if j==400 and r['applied']: env._d.qpos[8]+=.0002
                if j%5==0:
                    i=j//5
                    x=project(obs,c)
                    max_shift=max(max_shift,float(np.linalg.norm((x-original[i,:36])/s['sd'])))
                    goal=np.array(frames[0 if i==0 else i+1]['goal'])
                    prior=prev
                a=prior+(goal-prior)*((j%5+1)/5)
                obs,_,done,_,info=env.step(a)
                peak=np.maximum(peak,abs(env._d.qvel[:7]))
                if done: break
                prev=a
            assert info['reason']==r['terminal']['reason'] and j+1==r['steps'],r['name']
            rows.append(dict(name=r['name'],ticks=j+1,reason=info['reason'],peak_speed=peak.tolist(),
                last_delta=(a-prev).tolist(),last_request=a.tolist(),last_contacts=obs['privileged']['contacts'],
                first_action_tick=divergence(err),first_state_tick=divergence(track),
                initial_anchor_noise=(original[0,:7]-frames[0]['q'][:7]).tolist(),
                first_goal_error=(first-original[0,-7:]).tolist(),mae=np.abs(err).mean(0).tolist(),
                accumulated_abs_track=np.abs(track).sum(0).tolist(),max_shift=max_shift,
                grip_tick=next((round(f['t']*500) for f in frames if f['both']),None),
                expert_grip_tick=next((round(f['t']*500) for f in baseline if f['both']),None),
                windows={n:np.max(abs(track[:n]),0).tolist() for n in (1,5,10,20,50,100) if len(track)>=n}))
    (out/'audit.json').write_text(json.dumps(rows))
    print(len(rows))
if __name__=='__main__': audit()
