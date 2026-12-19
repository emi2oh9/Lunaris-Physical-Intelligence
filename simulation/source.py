import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(os.getenv("LUNARIS_SOURCE", ROOT.parent / "Lunaris-Lab-Robotics")).resolve()
REPORT = SOURCE / "engineering_remediation_reports"
MANIFEST = ROOT / "docs/source.json"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot():
    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=SOURCE).decode().strip("\n")
    files = [*REPORT.rglob("*"), SOURCE / "robotstudio_so101/so101.xml",
             *(SOURCE / "robotstudio_so101/assets").rglob("*"),
             *(SOURCE / "tests").glob("test_twin*.py"), SOURCE / "tests/test_robotics.py"]
    return dict(head=git("rev-parse", "HEAD"), status=git("status", "--short").splitlines(),
                diff=hashlib.sha256(git("diff", "--binary", "HEAD").encode()).hexdigest(),
                sha256={str(p.relative_to(SOURCE)): digest(p) for p in sorted(files)
                        if p.is_file() and "__pycache__" not in p.parts})


def verify():
    expected = json.loads(MANIFEST.read_text())
    for name, value in expected["sha256"].items():
        if digest(SOURCE / name) != value:
            raise RuntimeError(f"Baseline changed: {name}")


if __name__ == "__main__":
    if snapshot() != json.loads(MANIFEST.read_text()):
        raise SystemExit("Source snapshot mismatch")
    print("Source snapshot matches")
