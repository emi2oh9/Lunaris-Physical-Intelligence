import unittest
from pi13.writer import *


class Production(unittest.TestCase):
    def test_shard(self):
        s=json.loads((OUT/'shard.json').read_text())
        self.assertEqual(s['writer'],digest(ROOT/'pi13/writer.py'))
        self.assertEqual(s['success']['hash'],s['repeat'])
        self.assertEqual(s['failed']['terminal']['reason'],'slew')
        self.assertIsNone(s['failed']['terminal']['executed'])

    def test_contract(self):
        self.assertEqual(C,contract())
        self.assertEqual(len(ROWS),1300)
        for row in ROWS.values():
            check(row,BASE)
        r=ROWS['100070']
        for bad in [dict(r,split='heldout'),dict(r,config=dict(r['config'],seed=610000))]:
            with self.assertRaises(ValueError):
                check(bad,BASE)
        with self.assertRaises(ValueError):
            capacity(CAP,RESERVE+1,1)
        with self.assertRaises(ValueError):
            capacity(0,RESERVE,1)

    def test_release(self):
        report=json.loads((OUT/'audit.json').read_text())
        self.assertEqual(report['manifest'],digest(BASE/'manifest.json'))
        self.assertEqual(report['contract'],HASH)
        for split,n in C['budget'].items():
            self.assertEqual(sum(report['splits'][split]['outcomes'].values()),n)
            row=next(r for r in ROWS.values() if r['split']==split)
            self.assertEqual(audit(row)['schema'],SCHEMA)
