# Dataset contract v1

## Scenario and format

[Generator](../pilot/design.py) and [lock](../configs/pi11.lock) pin canonical sorted JSON SHA-256. The lock detects drift, with no cryptographic signer. Independent seed blocks start at 100000, 200000 and 300000. Groups of five remain in one partition. Uniform draws use independent seeded streams described in [PI-0.2](PI-0.2-report.md). Every custom combination is research OOD. Only exact original campaign cases retain prior validation.

|Partition|Cup X offset mm|Output X offset mm|OD mm|Locked attempts|
|---|---|---|---|---:|
|Training|−.35 to .05|−.35 to .05|31.99–32.15|1000|
|Validation|.06–.22|.06–.22|32.16–32.29|200|
|Held-out|.23–.55|.23–.65|32.30–32.50|200|

The held-out combination reserves larger geometry and positive shifts across randomized environmental conditions. Both Y offsets ±.4 mm, yaw ±4°, mass 10–30 g, pad friction .35–.8, pan ±12 mrad, survey bias ±.15 mm, encoder noise standard deviation 0–.0005 rad and servo gain .97–1.03. Noise is Gaussian. Output moves independently of the nominal expert. This joint shift confounds individual effects. Use separate factor sweeps for attribution.

Each split/seed folder holds meta.json and incremental gzip UTF-8 JSON lines in steps.gz. Atomic directory rename publishes an episode. Global manifest repeats metadata with seed, config hash including assignment, baseline hash, version, instruction, controller, counts, time, bytes, payload SHA-256, terminal metrics and intervention history. First row is reset. Each array is [observation, true qpos14, true qvel13, requested7, constrained7, executed7, reason]. Commands lead into this state. Reset actions and rejected outputs are null. The strict guard accepts unchanged or rejects outright, so constrained and executed are equal by construction. No clipping. Preserve full float precision. Time is simulation seconds. A post-step stop retains its actual command.

## Views

- Ground truth includes all generalized positions and velocities (seven robot joints then free cup XYZ and WXYZ or linear/angular velocity), integrated tool and cup poses, gap, current destination and solver contact geometry ID pairs including multiplicity. This is a state record, excluding solver internals, camera pixels and contact forces.
- Physical proxy has 22 floats, seven sensed positions, seven velocities, slide sum and current commanded destination pose. Encoders are ideal except configured angle noise. Destination assumes known task geometry. No real sensing claim.
- State research adds exact simulator cup and tool poses for 36 floats. These privileged poses would require estimation or tracking. Task instruction is constant in metadata. Policy projections exclude phase, timestamps, future waypoints, commands, outcomes and future states.
- Diagnostic fields include solver contacts, phase, true state, config, safety events and terminal metrics. Keep outside model features. Future visual view reserves synchronized timestamp, calibrated intrinsics/extrinsics and RGB/depth references. No images collected.
- [Training view](../pilot/views.py) checks the audited manifest and train membership, excludes failures and yields pre-decision inputs only. This is a logical boundary for trusted code, not filesystem isolation.

## Control

Use [PI joint order and exact bounds](interface.md). Absolute targets for five hinges in radians and two opposed slides in metres. World poses XYZ metres then unit WXYZ in right-handed Z-up frame. Physics, strict enforcement and recordings run at 500 Hz. Pilot references are original full-rate commands. For future 100 Hz decisions sample every fifth state. Ramp from previous accepted target to the current proposal with fractions 1/5 through 5/5. Route every substep through Controlled.step, terminate on rejection, never interpolate toward a future sample. Keep all five event rows including contacts and stops even between decisions. No camera or learned actions.

## Benchmark and PI-1.2 plan

Freeze model and preprocessing before a single held-out evaluation. Compare paired seeds with the deterministic reference and a static non-learning baseline repeating reset joint targets under the same guards and 22.32 s horizon. Score all attempts, separating unaided success, corrected completion, safety termination and task failure. Include exact nominal reference cases, single-factor cup XY, destination XY, OD, mass and friction sweeps and joint held-out shifts. Report per-group counts, completion fractions with binomial intervals, D/W/O placement error median, p95 and maximum, missing placements, contact points, sampled clearance failures, retention, interventions, simulated duration and wall-clock inference median/p95/max with 10 ms deadline misses. Never infer accuracy for unvisited stations.

PI-1.2 requires separate authorization. First preregister fresh independent closing-speed challenges and resolve safety review. Preserve strict defaults. Reserve untouched evaluation groups and predeclare new disjoint groups to replace spent pilot fixtures before production. Current 1000/200/200 definitions are attempt budgets, insufficient to guarantee 1000/200 successes and 200 blind cases. Predeclare any extension, retain every attempt and report selection effects. Verify storage headroom, enforce read isolation, test recovery and audit each shard before scaling. Fit normalization on training alone. No production generation or learning is authorized by this document.
