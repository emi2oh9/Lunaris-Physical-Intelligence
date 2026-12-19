import gzip
import unittest
import numpy as np
from pi12.audit import OUT,read,audit,json
from pi12.control import path,shape
from pi12.lock import lock,ROOT
from pi12.budget import allocation
from pi12.isolation import profile


class Engineering(unittest.TestCase):
    def test_closure(self):
        last=path[0][1]
        for j,(_,q) in enumerate(path,1):
            a=shape(q.copy(),j,'staged-v1')
            self.assertTrue(np.array_equal(a[:5],q[:5]))
            if j<476 or j>830:
                self.assertTrue(np.array_equal(a,q))
            self.assertEqual(a[5],a[6])
            self.assertLessEqual(abs(a[5]-last[5]),.00012)
            if 476<=j<=830:
                self.assertLessEqual(a[5],last[5])
            last=a

    def test_historical_traces(self):
        for seed in (100051,100052):
            trace=json.loads((OUT/f'trace-{seed}-original.json').read_text())
            with gzip.open(ROOT/f'datasets/pi11/train/{seed}/steps.gz') as f:
                lines=list(f)
            for t in trace['rows']:
                obs,q,v,a,_,u,_=json.loads(lines[t['j']])
                self.assertEqual((t['v'],t['q'],t['request'],t['executed']),(v[:7],q[:7],a,u))
            self.assertEqual(trace['stop'],'velocity')
            self.assertEqual(t['j'],782)

    def test_separation(self):
        data=lock()
        self.assertEqual(allocation(),dict(train=930,validation=185,heldout=185))
        self.assertEqual(len(data['blind']),120)
        self.assertEqual(len(set(x['group'] for x in data['blind'])),6)
        self.assertIn('(deny network*)',profile())
        self.assertIn('(subpath "/Users")',profile())
        self.assertFalse({100051,100052,300014}&{r['config']['seed'] for r in data['campaign']})

    def test_ledger(self):
        summary,comparisons=audit()
        self.assertEqual(json.loads((OUT/'summary.json').read_text()),summary)
        self.assertEqual(json.loads((OUT/'comparison.json').read_text()),comparisons)
        self.assertEqual(sum(x['staged']=='PASS' for x in comparisons),201)
        for x in read(OUT/'fresh.jsonl'):
            if x['outcome']=='PASS':
                self.assertEqual(x['retained_ticks'],2250)
            if x['stop']:
                self.assertIsNone(x['metrics'])
