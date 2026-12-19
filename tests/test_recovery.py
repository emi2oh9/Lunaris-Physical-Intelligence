import gzip,json,unittest
import numpy as np
from recovery.design import locked,DATA,OUT,MODEL
from recovery.policy import Policy
from recovery.env import Skills,Stop
from recovery.summarize import rows
from simulation.source import digest


class Recovery(unittest.TestCase):
    def test_seeds(self):
        groups=locked()
        ids=[r['seed'] for role,skills in groups.items() if role!='protocol' for group in skills.values() for r in group]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertTrue(all(910000<=i<960000 for i in ids))

    def test_no_motion_after_stop(self):
        e=Skills(locked()['screen']['1'][0],1)
        e.reset()
        e.goal=e.tgt.copy()
        a=e.prev.copy()
        a[1]+=.2
        with self.assertRaisesRegex(Stop,'slew'):
            e.advance(a,False)
        with self.assertRaises(RuntimeError):
            e.advance(e.prev,False)
        self.assertEqual(e.ticks,0)

    def test_reproduced_old_failures(self):
        self.assertEqual(len(json.loads((OUT/'audit.json').read_text())),30)
        for v in json.loads((OUT/'equivalence.json').read_text()).values():
            self.assertLess(max(v),1e-7)

    def test_dataset(self):
        records=json.loads((DATA/'manifest.json').read_text())['rows']
        self.assertLessEqual(sum(r['group']=='pilot' for r in records),200)
        self.assertEqual(sum(r['group']=='dagger' for r in records),25)
        for r in records:
            self.assertTrue(r['group'] in ('pilot','dagger'))
            self.assertEqual(digest(DATA/r['file']),r['sha256'])

    def test_goals(self):
        p=Policy('goal-1-1',MODEL)
        x=np.zeros(17)
        np.testing.assert_array_equal(p(x),np.zeros(4))
        x[4]=1
        self.assertGreater(p(x)[0],0)
        x[0]=3
        self.assertLess(p(x)[0],0)

    def test_checkpoints(self):
        for checkpoint in MODEL.glob('*.npz'):
            cfg=json.loads(checkpoint.with_suffix('.json').read_text())
            self.assertEqual(digest(checkpoint),cfg['sha256'])
            self.assertTrue(np.isfinite(cfg['loss']).all())

    def test_closed_loop(self):
        for gate in sorted(OUT.glob('gate-*.json')):
            record=json.loads(gate.read_text())
            k,name=record['skill'],record['policy']
            cohort=rows(OUT/f'dev-{k}-{name}.jsonl')
            self.assertEqual(len(cohort),20)
            self.assertEqual(record['success'],sum(r['reason']=='PASS' for r in cohort))
            for r in cohort:
                self.assertTrue(r['post_stop_blocked'])
                if r['reason']=='PASS':
                    self.assertLessEqual(r['peak'],.06)
                    self.assertLessEqual(r['tilt'],3.)
                    self.assertGreaterEqual(r['clearance'],5.)
                    if k==7:
                        self.assertEqual(set(r['errors']),set('DWO'))
                        self.assertLessEqual(max(r['errors'].values()),2)
                        self.assertEqual(r['setup'],0)
                item=json.load(gzip.open(OUT/f"{r['tag']}-{r['seed']}.gz"))
                policy=Policy(name,MODEL)
                for sample in item['samples']:
                    self.assertIsNone(sample['expert'])
                    self.assertFalse(sample['assisted'])
                    trace=item['trace'][sample['frame']]
                    self.assertEqual(trace['raw'],sample['network'])
                    self.assertTrue(np.allclose(policy(np.array(sample['x'])),trace['raw'],atol=1e-7))
                if k not in (4,5,6):
                    self.assertEqual(len(item['trace']),len(item['samples']))
