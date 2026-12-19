import gzip
import json
import unittest
import tempfile
from pathlib import Path
import numpy as np
from qualification.dataset import registry, partition, record
from qualification.controlled import Controlled, Scenario, sample, reference
from qualification.replay import OUT, compare, retention, LIMITS
from qualification.guard import Monitor
from qualification.schema import policy
from simulation.source import ROOT, digest
from safety.guard import Stop


class Qualification(unittest.TestCase):
    def test_campaign(self):
        rows = list(map(json.loads,(OUT/"ledger.jsonl").read_text().splitlines()))
        guarded = list(map(json.loads,(OUT/"guarded.jsonl").read_text().splitlines()))
        self.assertEqual((len(rows),len(guarded)),(206,206))
        for i,(r,g) in enumerate(zip(rows,guarded),1):
            self.assertEqual((r["replay"]["id"],g["id"]),(i,i))
            self.assertFalse(compare(r)["mismatch"])
            self.assertTrue(all(v==0 for v in r["delta"].values()))
            self.assertAlmostEqual(r["duration_s"],22.32,places=10)
            if i in LIMITS["expected_failures"]:
                self.assertFalse(g["success"])
                self.assertTrue(g["interventions"])
            else:
                self.assertTrue(g["success"])
                for k,v in g["metrics"].items():
                    self.assertEqual(v,r["archived"][k])

    def test_rates(self):
        rows = json.loads((OUT/"rates.json").read_text())
        self.assertEqual(len(rows),15)
        for r in rows:
            self.assertTrue(r["terminal"]["success"])
            self.assertEqual(r["steps"],11160)

    def test_partition(self):
        groups = registry()
        with self.assertRaises(ValueError):
            partition(Scenario(10001))
        rows = json.loads((ROOT/"datasets/qualification.json").read_text())
        self.assertEqual(len(rows),3)
        for r in rows:
            self.assertEqual(partition(Scenario(**r["scenario"])),r["partition"])
            file = ROOT/"datasets"/(r["episode"]+".jsonl.gz")
            self.assertEqual(digest(file),r["sha256"])
            with gzip.open(file) as f:
                for i,line in enumerate(f):
                    row = json.loads(line)
                    self.assertEqual(len(policy(row["observation"])),22)
                self.assertEqual(i,11160)
                self.assertTrue(row["success"])
            with tempfile.TemporaryDirectory() as folder:
                self.assertEqual(record(groups[r["partition"]],Path(folder)),r)

    def test_variations(self):
        ranges = {"x":(-1,1),"mu":(.3,.8)}
        self.assertEqual(sample(40001,ranges),sample(40001,ranges))
        with self.assertRaises(ValueError):
            Scenario(40001,noise=float("nan"))
        c = registry()["heldout"]
        env = Controlled(c)
        obs,_ = env.reset()
        self.assertAlmostEqual(obs["privileged"]["cup"][0],.20835)
        self.assertAlmostEqual(env._m.geom("O").pos[0],.05835)
        self.assertEqual(obs,env.reset()[0])
        original = policy(obs)
        obs.update(phase=999,privileged={},future_action=[1],success=True)
        self.assertEqual(policy(obs),original)

    def test_safety(self):
        c = registry()["train"]
        env = Controlled(c)
        for value,reason in [(np.nan,"nonfinite"),(np.inf,"nonfinite"),(6,"range"),(.4,"slew")]:
            obs,_ = env.reset()
            a = next(reference(c))
            a[0] = value
            _,reward,done,_,info = env.decide(lambda _:a,obs)
            self.assertTrue(done)
            self.assertEqual(reward,0)
            self.assertEqual(info["intervention"]["reason"],reason)
            with self.assertRaises(RuntimeError):
                env.step(a)
        env.reset()
        env.emergency_stop()
        self.assertTrue(env.done)
        env.reset()
        self.assertFalse(env.done)

    def test_monitor(self):
        env = Controlled(registry()["train"])
        env.reset()
        d,m = env._d,env._m
        with self.assertRaisesRegex(Stop,"retention"):
            retention(d,m,4)
        guard = Monitor()
        prev = env._previous
        def check():
            guard.check(m,d,env._poses(),"R",2,prev,1)
        d.ctrl[:] = prev
        d.ctrl[5:] -= .00005
        d.qvel[5:] = -.07
        check()
        check()
        with self.assertRaisesRegex(Stop,"velocity"):
            check()
        d.qvel[5:] = 0
        d.qpos[7] = .5
        with self.assertRaisesRegex(Stop,"workspace"):
            check()
        env.reset()
        d = env._d
        for a in reference(env._c):
            env.step(a)
            if d.ncon:
                break
        with self.assertRaisesRegex(Stop,"contact"):
            guard.check(m,d,env._poses(),"O",0,prev,1)
