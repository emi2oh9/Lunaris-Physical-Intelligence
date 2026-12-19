# Lunaris Physical Intelligence

Lunaris Robotics’ embodied AI research initiative studies how robots can learn laboratory manipulation across platforms. PI-0.1 provides a local dry simulation and one deterministic demonstration. **R4.2 engineering freeze remains HOLD.**

## Reproduce on Apple Silicon

Run from this directory with the existing sibling checkout, including its untracked engineering_remediation_reports directory. A clean checkout of HEAD alone lacks the evidence. Python 3.12.16 and the versions in requirements.txt were already available. No installation, network or display is needed here.

```sh
export LUNARIS_SOURCE="$HOME/Documents/Lunaris-Lab-Robotics"
P="$LUNARIS_SOURCE/.venv/twin/bin/python"
"$P" -B -m simulation.source
"$P" -B -m unittest discover -v
"$P" -B -m demonstrations.record
"$P" -B -m simulation.source
```

Tests compare against the supplied recording before regeneration. The recorder atomically replaces datasets/smoke.jsonl.gz using configs/smoke.json. Keep seed 1 for acceptance. For a separate nominal experiment call demonstrations.record.record(config_path, output_path) with pathlib Paths and a distinct destination. Schema 1 accepts case nominal and integer seed 1–100. Only seed 1 was qualified here.

[Interface](docs/interface.md) · [Engineering report](docs/PI-0.1.md) · [Source manifest](docs/source.json) · [Next milestone](docs/PI-0.2.md)

Simulation, environments, safety, evaluation and demonstrations contain the working implementation. The remaining research, learning and hardware directories reserve module boundaries. Hardware is empty.
