import gzip
import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from demonstrations.record import record
from environments.transfer import Transfer
from safety.guard import check, Stop
from simulation.controller import expert, path
from simulation.source import ROOT, MANIFEST, REPORT, digest, snapshot


class Acceptance(unittest.TestCase):
    def test_snapshot(self):
        self.assertEqual(snapshot(), json.loads(MANIFEST.read_text()))

    def test_stop_reset(self):
        env = Transfer()
        initial, _ = env.reset()
        self.assertEqual(env._m.opt.timestep, .002)
        self.assertEqual([env._m.actuator(i).name for i in range(7)],
                         "shoulder_pan shoulder_lift elbow_flex wrist_flex wrist_roll left right".split())
        self.assertFalse(env.step(next(expert(1)))[2])
        self.assertEqual(env.emergency_stop()["reason"], "emergency")
        with self.assertRaises(RuntimeError):
            env.step(None)
        self.assertEqual(initial, env.reset()[0])
        self.assertNotEqual(initial, env.reset(seed=2)[0])

    def test_reject(self):
        env = Transfer()
        for value, reason in [(np.nan, "nonfinite"), (np.inf, "nonfinite"), (5, "range"),
                              (.5, "slew"), (None, "schema")]:
            obs, _ = env.reset()
            a = next(expert(1))
            a[0] = value if value is not None else 0
            after, reward, done, truncated, info = env.step(a if value is not None else a[:6])
            self.assertEqual((after, reward, done, truncated), (obs, 0, True, False))
            self.assertEqual(info["reason"], reason)
            self.assertIsNone(info["executed"])
            with self.assertRaises(RuntimeError):
                env.step(a)

    def test_state_guards(self):
        env = Transfer()
        for reason in ("velocity", "position", "workspace", "contact", "solver"):
            env.reset()
            d, poses = env._d, env._poses()
            if reason == "velocity":
                d.qvel[5] = .07
            elif reason == "position":
                d.qpos[6] = .03
            elif reason == "workspace":
                poses[0, 0] = 1
            elif reason == "solver":
                d.qpos[0] = np.nan
            else:
                for a in expert(1):
                    env.step(a)
                    if d.ncon:
                        break
            with self.assertRaisesRegex(Stop, reason):
                check(env._m, d, poses, "O" if reason == "contact" else "R")

    def test_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            replay = Path(folder) / "repeat.gz"
            result = record(ROOT / "configs/smoke.json", replay)
            smoke = ROOT / "datasets/smoke.jsonl.gz"
            with gzip.open(smoke) as original, gzip.open(replay) as repeat:
                self.assertEqual(original.read(), repeat.read())
            expected = json.loads((REPORT / "evidence/run001.json").read_text())["summary"]
            for key, value in result["metrics"].items():
                if isinstance(value, float):
                    self.assertAlmostEqual(value, expected[key], delta=1e-9)
                else:
                    self.assertEqual(value, expected[key])
            self.assertTrue(result["success"])
            actions = expert(1)
            with gzip.open(replay) as stream:
                for i, line in enumerate(stream):
                    row = json.loads(line)
                    if i:
                        self.assertEqual(row["executed"], next(actions).tolist())
                        self.assertEqual(row["success"], i == len(path))
                        self.assertEqual(row["reason"], "PASS" if i == len(path) else None)
                    else:
                        self.assertEqual(row["source"], digest(MANIFEST))
                    obs = row["observation"]
                    self.assertAlmostEqual(obs["time"], i*.002, delta=1e-10)
                    s, p = obs["sensor"], obs["privileged"]
                    self.assertEqual(s["gap"], sum(s["q"][5:]))
                    for vec in [s["q"], s["dq"], s["target"], p["tool"], p["cup"]]:
                        self.assertEqual(len(vec), 7)
                        self.assertTrue(np.isfinite(vec).all())
                    for pose in [s["target"], p["tool"], p["cup"]]:
                        self.assertAlmostEqual(np.linalg.norm(pose[3:]), 1, places=10)
                    self.assertTrue(all(len(pair) == 2 for pair in p["contacts"]))
            self.assertEqual(i, 11160)

    def test_archived_campaign(self):
        # Upstream verify.py rewrites trajectory.csv. Only execute an isolated copy.
        import shutil
        import subprocess
        import sys
        from simulation.source import SOURCE, verify
        verify()
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            copy = work / REPORT.name
            shutil.copytree(REPORT, copy, ignore=shutil.ignore_patterns("__pycache__"))
            assets = Path("robotstudio_so101/assets")
            shutil.copytree(SOURCE / assets, work / assets)
            subprocess.run([sys.executable, "-B", "verify.py"], cwd=copy,
                           stdout=subprocess.DEVNULL, check=True)
            failed = {i for i in range(1, 207) if json.loads(
                (copy / f"evidence/run{i:03}.json").read_text()
            )["summary"]["classification"] != "PASS"}
            self.assertEqual(failed, {165, 166, 169, 173, 174})
