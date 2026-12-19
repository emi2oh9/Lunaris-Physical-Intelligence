import json,tempfile,unittest
from pathlib import Path
from pilot.run import episode,load,BASE,ROOT
from pilot.views import training_inputs,project,ramp


class Pilot(unittest.TestCase):
    def test_lock(self):
        data=load()
        rows=data['rows']
        self.assertEqual(len(set(r['config']['seed'] for r in rows+data['fresh'])),1432)
        for k in ['x','ox','od']:
            sets=[{r['config'][k] for r in rows if r['split']==s} for s in ('train','validation','heldout')]
            self.assertEqual(list(map(len,sets)),[1000,200,200])
            self.assertLess(max(sets[0]),min(sets[1]))
            self.assertLess(max(sets[1]),min(sets[2]))

    def test_views(self):
        for s in [200000,300000,100070]:
            with self.assertRaises(ValueError):
                next(training_inputs(s))
        self.assertEqual(len(next(training_inputs(100000))),22)
        self.assertEqual(len(next(training_inputs(100000,True))),36)
        self.assertEqual(ramp([0]*7,[1]*7)[0].tolist(),[.2]*7)
        with self.assertRaises(ValueError):
            ramp([0]*7,[float('nan')]*7)

    def test_restart(self):
        row=load()['rows'][0]
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t)
            partial=folder/'train/.100000.partial'
            partial.mkdir(parents=True)
            (partial/'steps.gz').write_bytes(b'truncated')
            meta=episode(row,folder)
            self.assertEqual(meta['hash'],json.loads((BASE/'manifest.json').read_text())[0]['hash'])
            self.assertEqual(meta,episode(row,folder))
            (folder/'train/100000/steps.gz').write_bytes(b'invalid')
            with self.assertRaises(ValueError):
                episode(row,folder)

    def test_fresh(self):
        rows=json.loads((ROOT/'results/pi11/safety.json').read_text())
        self.assertEqual(len(rows),64)
        for a,b in zip(rows[::2],rows[1::2]):
            self.assertEqual(a['config'],b['config'])
            self.assertLessEqual(len(b['accepted_transients']),2)
            if a['group']=='negative' and a['config']['bias']:
                self.assertEqual((a['stop'],b['stop']),('slew','slew'))
            if a['outcome']=='PASS':
                self.assertEqual(a['metrics'],b['metrics'])
