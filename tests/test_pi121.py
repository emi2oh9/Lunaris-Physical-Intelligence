import unittest
import json
from pi121.protocol import protocol,OUT,ROOT,sha,digest
from pi121.isolated import definitions,FILE
from pi121.inject import witness
from pi121.boundaries import run
from pi121.readiness import contract,resume,CAP,RESERVE,VERSION


def rows(name):
    return list(map(json.loads,(OUT/(name+'.jsonl')).read_text().splitlines()))


class NegativeControls(unittest.TestCase):
    def test_protocol(self):
        self.assertEqual(sha(definitions()),FILE.with_suffix('.lock').read_text().strip())
        for filename,expected in [('faults',protocol()['faults']),('isolated',definitions()['cases']),
                                  ('cases',protocol()['cases'])]:
            records=rows(filename)
            self.assertEqual([{k:r[k] for k in s} for r,s in zip(records,expected)],expected)
            self.assertEqual(len(records),len(expected))

    def test_integrated(self):
        raw=rows('faults')
        self.assertEqual([r['id'] for r in raw if r['status']!='PASS'],['loss','clearance'])
        masked=[r for r in raw if r['status']=='MISS']
        self.assertEqual([r['reason'] for r in masked],['velocity','workspace'])
        self.assertGreater(abs(masked[0]['witness']['dq'][5]),.06)
        self.assertLess(masked[1]['witness']['q'][9],.03)
        for r in raw+rows('isolated'):
            self.assertTrue(witness(r['id'],r['witness']))
            self.assertEqual(r['refused'],[True,True])
            self.assertFalse(r['terminal']['success'])
            if r['kind']=='command':
                self.assertIsNone(r['terminal']['executed'])
                self.assertTrue(r['witness']['unchanged'])
            if r in masked:
                self.assertEqual(r['termination_latency'],0)
                continue
            self.assertEqual(r['status'],'PASS')
            self.assertEqual(r['reason'],r['expected'])
            self.assertEqual(r['detection_latency'],0)
            self.assertEqual(r['termination_latency'],9 if r['id']=='clearance' else 0)
            if r['id']=='clearance':
                self.assertTrue(r['witness']['sample'])
                self.assertGreater(r['terminal']['metrics']['clearance_flags'],0)

    def test_boundaries(self):
        checks=run()
        self.assertEqual(checks,json.loads((OUT/'boundaries.json').read_text()))
        self.assertTrue(all(r['passed'] for r in checks))

    def test_positive(self):
        positive=[r for r in rows('cases') if r['group']!='sensitivity']
        self.assertEqual(len(positive),12)
        for r in positive:
            self.assertTrue(r['terminal']['success'])
            self.assertFalse(r['events'])
            self.assertEqual(r['steps'],11160)
            self.assertEqual(r['bilateral_ticks'],2250)
            self.assertLessEqual(r['peak'],.06)
            m=r['terminal']['metrics']
            self.assertFalse(m['clearance_flags'] or m['unexpected_points'])
            self.assertLessEqual(max(m[k+'_mm'] for k in 'DWO'),2)

    def test_contract(self):
        c=contract()
        self.assertEqual(c,json.loads((OUT/'contract.json').read_text()))
        self.assertEqual(VERSION,'PI13-staged-v1-strict-500')
        self.assertEqual(c['budget'],dict(train=930,validation=185,heldout=185))
        self.assertEqual((CAP,RESERVE),(12*1024**3,20*1024**3))
        start=dict(id='100070',stage='reserved',contract=sha(c))
        stop=dict(start,stage='interrupted')
        fail=dict(start,stage='terminal',payload='dummy',ticks=20,reason='velocity',events=['velocity'],success=False)
        args=(0,RESERVE+CAP,CAP)
        self.assertEqual(resume(c,[start,stop],*args),{'100070':'interrupted'})
        self.assertFalse(resume(c,[start,stop,start,fail],*args))
        for journal in ([start,fail,start],[start,start],[dict(start,id='610000')],
                        [dict(start,id='100000')],[dict(start,contract='old')],
                        [start,dict(fail,success=True)],
                        [start,fail,dict(start,id='100071'),dict(fail,id='100071')]):
            with self.assertRaises(ValueError):
                resume(c,journal,*args)
        for amounts in [(1,RESERVE+CAP,CAP),(0,RESERVE,1)]:
            with self.assertRaises(ValueError):
                resume(c,[],*amounts)

    def test_norm(self):
        from pi121.norm import run as norm
        cases=norm()
        self.assertEqual(cases,json.loads((OUT/'norm.json').read_text()))
        self.assertTrue(all(r['passed'] for r in cases))
