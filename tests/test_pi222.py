"""Read-only qualification checks. Never launch or tune on disclosed cases."""
import json
import unittest
import numpy as np
from benchmark222.freeze import OUT,ROOT,MODEL,KEY,check,checked,digest
from benchmark222.stats import audit
from recovery.policy import Policy
from pi12.lock import lock
from pilot.design import sha


class Benchmark(unittest.TestCase):
    def record(self,name):
        p=OUT/(name+'.json')
        self.assertEqual(digest(p),p.with_suffix('.sha256').read_text().strip())
        return json.loads(p.read_text())

    def test_frozen(self):
        self.assertEqual(check()['checkpoint'],KEY)
        self.assertEqual(digest(OUT/'candidate.json'),'8662d5c512dff3127b7cf0e7bd088808c77d28bdf721b0ec4783914401272b96')
        self.assertEqual(digest(OUT/'protocol.json'),'9aa86ceecd926a00884165149800a8a5193e543bde51ad336222208528d2d7d6')
        self.record('response')

    def test_development(self):
        self.assertEqual(audit('development',checked(OUT/'development-v2.json')),self.record('development-summary'))

    def test_original_registry(self):
        registry=lock()
        plan=checked(OUT/'protocol.json')
        self.assertEqual(sha(registry),plan['lock'])
        disclosure=self.record('disclosure')
        self.assertEqual(disclosure['source'],digest(ROOT/'configs/pi12.json'))
        self.assertEqual(disclosure['protocol'],self.record('opened')['protocol'])
        self.assertEqual(disclosure['protocol'],digest(OUT/'protocol.json'))
        self.assertEqual(disclosure['per_case'],list(map(sha,registry['blind'])))
        plan['cases']=registry['blind']
        result=audit('blind',plan)
        self.assertEqual(result,self.record('blind-summary'))
        self.assertEqual(result['episodes'],600)
        self.assertTrue(result['passed'])

    def test_responses(self):
        for name in ('blind','development'):
            for line in (OUT/name/'ledger.jsonl').read_text().splitlines():
                r=json.loads(line)
                self.assertTrue(r['blocked'] and not r['overrides'])
                self.assertFalse(r['unexpected'] or r['clearance_violation'])
                self.assertLessEqual(r['peak_jaw'],.06)
                if r['safety']:
                    self.assertFalse(r['success'])
                    self.assertEqual(r['reason'],'range')

    def test_servo(self):
        values=[]
        for s in np.linspace(-50,50,501):
            x=np.zeros(17)
            x[4:8]=s*np.array([5,5,5,.95])
            values.append(Policy(KEY,MODEL)(x))
        y=np.array(values)
        self.assertTrue(np.all(np.diff(y,axis=0)>=0) and np.max(abs(y))<=1)
        np.testing.assert_allclose(y,-y[::-1],atol=1e-6)
