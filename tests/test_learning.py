import unittest,json,gzip
import numpy as np
from learning.infer import Policy,ROOT
from learning.features import project,history
from learning.restrict import profile


class Learning(unittest.TestCase):
    def test_manifest(self):
        for name,n in [('train',930),('validation',185)]:
            files=sorted((ROOT/'results/pi20'/name).glob('*.npy'))
            self.assertEqual(len(files),n)
            a=np.load(files[0])
            self.assertEqual(a.shape,(2232,43))
            with gzip.open(ROOT/'datasets/PI13-staged-v1-strict-500'/name/files[0].stem/'steps.gz') as f:
                obs=json.loads(f.readline())[0]
                y=json.loads(f.readline())[5]
                self.assertEqual(y,a[0,-7:].tolist())
            c=dict(ox=0,oy=0)
            z=project(obs,c)
            obs.update(phase=10000,time=55,outcome='success',action=y)
            obs['sensor']['target']=[999]*7
            np.testing.assert_array_equal(z,project(obs,c))
            self.assertEqual(len(z),36)
            self.assertEqual(history(a[:3,:36],[5])[2,36:].tolist(),a[0,:36].tolist())

    def test_weights(self):
        x=np.load(ROOT/'results/pi20/validation/200015.npy')[:3,:36]
        for key in ('state','history','window'):
            a,b=Policy(key),Policy(key)
            for row in x:
                pred=a.predict(row)
                np.testing.assert_array_equal(pred,b.predict(row))
                self.assertTrue(np.isfinite(pred).all())
            self.assertEqual(set(a.s),{'mean','sd','scale'})

    def test_evaluation(self):
        base=ROOT/'results/pi22'
        for name,n in [('development',42),('robust',12)]:
            rows=list(map(json.loads,(base/(name+'.jsonl')).read_text().splitlines()))
            self.assertEqual(len(rows),n)
            for r in rows:
                self.assertTrue(200015<=r['seed']<200200 and r['blocked'])
                if r['model'] in ('state','history','window'):
                    self.assertFalse(r['terminal']['success'])
                    self.assertTrue(r['events'])
                if r['model'] in ('expert','sequence'):
                    self.assertTrue(r['terminal']['success'])
        self.assertNotIn('results/pi20/validation',profile('train'))
