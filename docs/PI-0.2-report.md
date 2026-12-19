# PI-0.2 engineering record

## Preservation and reproduction

Keep the complete sibling checkout at b925e0ac7f2198558910819cc560102605d288f0 together with all 20 status entries in [source.json](source.json). The manifest lists 242 SHA-256 hashes. Preserve the entire untracked engineering_remediation_reports directory including campaign.py, candidate.xml, cycles.csv, verify.py, drawings, ledger, trajectory, validation text and all evidence/runNNN.json files. Git alone loses this campaign. The model builder needs robotstudio_so101/so101.xml and its assets. The archived verifier and original acceptance suite additionally require the remaining manifest files and Git state. Keep PI sources, configs, datasets and results together. [Original PI checksums](pi01.sha256) cover PI-0.1. Use the existing arm64 macOS Python 3.12.16 environment and [pinned packages](../requirements.txt). No standalone copy of the source or interpreter is bundled.

Run from PI root. Regeneration replaces PI-0.2 results only. Use qualification.resume for an interrupted valid guarded prefix.

```sh
export LUNARIS_SOURCE="$HOME/Documents/Lunaris-Lab-Robotics"
P="$LUNARIS_SOURCE/.venv/twin/bin/python"
shasum -a 256 -c docs/pi01.sha256
"$P" -B -m simulation.source
"$P" -B -m qualification.replay
"$P" -B -m qualification.guarded
"$P" -B -m qualification.rates
"$P" -B -m qualification.dataset
"$P" -B -m unittest discover -v
"$P" -B -m simulation.source
```

## Complete campaign and failures

[Ledger](../results/ledger.jsonl) stores each archived and independently simulated summary, signed deltas, termination, duration, monitor flags and scenario. The ordered fields are ID, source group, grams, pad friction, pan mrad, feedback delay ticks, seed, OD mm, survey bias mm and calibration enabled. The local PI builder and schedule adapt campaign.py. PI initializes MuJoCo, computes controls and scores the trajectory before comparison. The fixed forensic expert has no policy input. It monitors PI-0.1 limits without early termination so failed controls can reach their archived endpoints. [Rules fixed before execution](../configs/comparison.json) use absolute 1e−9 in reported units, zero relative tolerance and exact discrete matches. This retains PI-0.1 rounding allowances. Each run covered 11,160 steps, 22.32 s within 1e−10 s. All numeric differences were zero across 206 cases.

|Group|Passed|Maximum station error mm|
|---|---:|---:|
|Nominal|100/100|1.113101|
|Compatible operating|64/64|1.103785|
|Bore sensitivity|32/32|1.065798|
|Calibration|2/4|2.179027|
|Stress|3/6|232.929533|

Operating combines OD 32.5 operating rows and 32 mm id_check rows. OD 31.5 is sensitivity only. Nominal and operating had zero unintended contacts and clearance flags. Calibration 165/166 failed placement. Stress 169 failed seating, error, retention, contact and clearance. Stress 173/174 failed error and contact. No unexpected regressions. Diagnostic matches never count as manipulation success.

## Safety findings

[Enforced run](../results/guarded.jsonl) separately evaluates deterministic checks with immediate stops. The original .06 m/s measured slide cap would interrupt successful cases 56, 120, 141, 144, 186, 190 and 195. Their brief phase 2 closing peaks reached .075293 m/s. The experimental monitor allows at most two 2 ms samples per episode up to .08 m/s during symmetric commanded closure in phase 2 with neither jaw opening. This rounded ceiling is fitted to observed simulation motion and requires independent validation. Original action slew, arm limits and scoring remain unchanged. The policy-facing Controlled environment retains the stricter PI-0.1 speed cap. Both enforce positive bilateral unsupported retention on every carry tick. Interventions terminate with zero reward. Simulation checks give no physical safety certification.

## Decision rate experiment

[Results](../results/rates.json) retain every change of the active geometry pair set, including initial state, and terminal metrics. Seeds 1, 50 and 100 used causal linear ramps from the last command to the latest expert sample. Physics, safety and scoring stayed at 500 Hz. All 15 passed. RMS compares actual five-joint state to the full-rate reference across time and joints. Jaw RMS includes compliant grip deflection. Lag measures ramp completion after sampling, excluding compute and transport. A change just after sampling can additionally wait one interval.

|Hz|Ramp ms|First bilateral delay vs 500 Hz, ms|Arm RMS rad approx.|Jaw RMS mm approx.|Pair states logged|Worst placement mm|
|---|---:|---:|---:|---:|---:|---:|
|500|0|0|.000435|1.502|23|.92907|
|100|8|8|.002531|1.505|23|.92936|
|50|18|18|.005196|1.512|29–33|.93048|
|20|48|48–50|.013180|1.554|41–48|.92672|
|10|98|104–106|.026351|1.681|46–49|.92938|

Start with 100 Hz decisions for the smallest measured tracking and grip delay among reduced rates. This is a sampled expert proxy on three nominal seeds. It does not establish learned performance. Keep lossless 500 Hz schema records including every contact point pair and terminal transition. Derive decision views every fifth tick with interval events retained separately. The rate study stores transition summaries only.

The enforced run completed 201 successes with identical scoring metrics. Cases 165, 166, 173 and 174 stopped on initial slew before integration. Case 169 stopped on velocity at step 1083 (2.166 s). The guarded file was resumed after ID 165. Tests check all IDs, exact successful metrics and five stops. The original forensic ledger remains the full diagnostic record.

## Variation and schema qualification

Use qualification.controlled.Scenario with fixed values or sample(seed, ranges) for independent uniform draws across selected intervals in sorted key order. Seed is an integer 10000–999999. Sampling uses NumPy [seed,1], noise [seed,2], survey seed+9000. All custom combinations are research OOD, including values overlapping archived settings. Nominal, compatible, sensitivity and diagnostic membership is reserved for the exact schedule in qualification.model. Nominal uses seeds 1–100, initial XY offsets independently uniform ±0.5 mm, mass 15 g, OD 32 mm, friction .8. The compatible factorial uses 10/30 g, .3/.8 friction, ±12 mrad pan, 0/20 ms delayed feedback and ±.15 mm survey bias. Stress and calibration pairs are negative-control research only. Archive seeds repeat for paired comparisons and must never define training splits.

|Research keys|Bounds|Meaning|
|---|---|---|
|x,y|±2 mm|Replace initial jitter relative to R|
|ox,oy|±3 mm|Translate O fixture and scoring goal, leave expert nominal|
|yaw|±15 degrees|Cup rotation about world +Z|
|mass|10–30 g|Distributed bottom and walls|
|od|31.5–33 mm|Outer diameter with fixed 2 mm walls|
|mu|.05–.8|Pad sliding coefficient|
|pan,bias|±12 mrad, ±3 mm|Synthetic pan offset and common survey bias, three independent uniform ±.08 mm errors|
|noise|0–.001 rad|Independent zero-mean Gaussian standard deviation on five observed angles per tick|
|response|.9–1.1|Scale position servo proportional gain and matching position bias term, unchanged damping|

See [units and bounds](interface.md). Every forensic reset and step checks finite float64 values, lengths, quaternion norm within 1e−10, time and contact IDs. Seven joint targets remain radians then metres. Sensor-only policy projection has 22 floats in order q7, dq7, gap, current destination pose7. XYZ world metres, right-handed Z up, WXYZ local-to-world. Exact cup and gripper poses and contact pairs remain privileged. Time, phase, metadata, future commands, intermediate waypoints, labels and outcomes are excluded. Policy callbacks receive a tuple and submit through Controlled.step. This assumes trusted local code, with no adversarial process isolation. A production runner must isolate untrusted models. No physical sensor accuracy is asserted.

## Partition protocol and PI-1 plan

[Registry](../configs/partitions.json) assigns three full research episodes by exact configuration. [Metadata](../datasets/qualification.json) binds files to source, schema, controller and split. Each gzip JSONL begins with reset then one observation and executed command per transition. Three 11,160-step recordings passed and regenerated identically. Every file is qualification-only, including the train slot. Unknown configurations are rejected. Registry validation rejects shared seeds, initial XY, output XY or OD between groups. Treat these inspected fixtures as split tests only.

Before PI-1 generation, freeze a fresh, independently seeded registry of disjoint scenario families with reserved object, destination and geometry ranges. Quarantine failures and interventions. Enforce exact membership and file hashes before loading, split episodes before windowing, derive normalization only from training and keep evaluation data inaccessible to training. Validate the provisional jaw rule on fresh scenarios before adoption. Pilot lossless recording and 100 Hz causal views, audit event coverage and estimate storage before authorizing volume. No PI-1 generation started.

**PI-0.2 PASS for simulation regression qualification.** R4.2 freeze remains HOLD. Local cost $0. No new dependencies, hardware access, installs, training, commits or pushes. Reproduction requires existing local assets and pinned runtime. No independent second machine was tested.
