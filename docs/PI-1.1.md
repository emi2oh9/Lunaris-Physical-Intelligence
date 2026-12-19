# PI-1.1 engineering and integrity report

**HOLD for production.** The locked [gates](pi11-gates.md) required ten independent clean recoveries to consider the transient. There were zero. Keep .06 m/s strict for policy and demonstrations. R4.2 remains HOLD. Simulation evidence has no physical safety authority.

## Evidence

[PI-0.2 preservation](pi02.sha256) covers all 53 pre-existing workspace files, including PI-0.1 checksums, tests, data, configs and archived comparisons. Both checksum sets, [242 source hashes](source.json), Git state and 12 prior tests passed. The expanded suite has 16 tests. Keep b925e0ac7f2198558910819cc560102605d288f0 and its 20 untracked status entries. Git cannot restore the untracked engineering_remediation_reports directory. The simulation needs robotstudio_so101/so101.xml and the referenced assets, PI builder, controller, scorer, guard and configs. Original smoke tests additionally need candidate.xml. Verification requires the complete hashed tree including campaign.py, verify.py, all run JSONs, cycles, ledger, drawings and original tests. See [preservation details](PI-0.2-report.md). Keep the existing arm64 Python 3.12.16 twin interpreter with pinned requirements including MuJoCo 4.2.0 and NumPy 2.5.5. No new installations or paid services. Cost $0.

## Safety evidence

[Primary results](../results/pi11/safety.json) contain 32 pairs. Nominal 8/8, variation 8/8 and boundary 8/8 completed under each rule, with identical metrics and worst error 1.575346 mm. Each success retained 2250 carry ticks. Both guards rejected four biased controls before stepping and four low-friction trials for velocity (peak up to .138045 m/s). No unexpected primary failure. No allowed transient occurred. Stops have no inferred final placement. Contact changes are active geometry pair sets. Crossings record tick and both signed slide speeds, each tick 2 ms.

[Supplemental lateral sweep](../results/pi11/lateral.json) varied signed Y offsets .25–.70 mm. All 20 pairs passed without using the transient, maximum placement error .620140 mm. [Post hoc training review](../results/pi11/posthoc.json) deliberately selected the two training stops. Both repeated under strict enforcement and completed under experimental enforcement after one 2 ms excursion each (.0613255 and .0709319 m/s). These selected cases cannot establish independent benefit. No held-out failure was used to tune or review the rule. The 108 paired-study executions are separate from the 100 recorded pilot attempts. Interrupted recording recovery was also tested by replaying a training sample in temporary storage.

## Pilot audit

[Manifest](../datasets/pi11/manifest.json) · [Audit](../results/pi11/audit.json) · [Locked design](../configs/pi11.json)

|Split|Attempts|Success|Stopped|
|---|---:|---:|---|
|Train|70|68|100051 and 100052 at tick 782|
|Validation|15|15|None|
|Held-out fixtures|15|14|300014 at tick 775|

All three stops were velocity interventions. No replacements. The successful subset underrepresents challenging grips. Report unconditional rates with all attempts. The audit read 1,084,859 integrated steps plus 100 resets, checking exact membership, unique payloads, hashes, timestamps, dimensions, finite values, command equality, terminal status and no intervened successes. A regenerated episode matched its original compressed hash. The pilot fixtures are spent for integrity work. Keep genuinely blind evaluation cases separate.

Six local workers took 60.88 s elapsed for the pilot command, 355.28 summed worker seconds inside episodes. Average attempt 3.55 worker s and 5.144 MB. Success mean 3.65 worker s and 5.292 MB. Total compressed payload 514,409,661 bytes. Directory allocation 543,460 KiB. Available local storage approximately 276 GiB before and 275 GiB after. Decimal projections use successful payload mean and worker times, excluding failures, backups, metadata and validation.

|Successes|GB|Worker time|Ideal six-worker time|
|---|---:|---:|---:|
|100|.529|6.1 min|1.0 min|
|1,000|5.292|60.9 min|10.1 min|
|10,000|52.921|10.15 h|1.69 h|

## Reproduce

Run from PI root. The pilot reuses completed episodes. A partially written episode restarts at reset with its original seed. Use one coordinator at a time. Audit before consuming files. Preserve failed or corrupt artifacts for investigation. No mid-step checkpointing.

```sh
P=../Lunaris-Lab-Robotics/.venv/twin/bin/python
shasum -a 256 -c docs/pi01.sha256
shasum -a 256 -c docs/pi02.sha256
"$P" -B -m simulation.source
"$P" -B -m pilot.fresh
"$P" -B -m pilot.probe
"$P" -B -m pilot.run
"$P" -B -m pilot.review
"$P" -B -m pilot.audit
"$P" -B -m unittest discover -v
"$P" -B -m simulation.source
```

[Dataset contract and next milestone](pi11-spec.md)
