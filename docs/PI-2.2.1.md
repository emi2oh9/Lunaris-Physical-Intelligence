# PI-2.2.1 · Adaptive robotic learning and recovery

**PASS for the preregistered simulation development cohort.** All 20 complete sequences passed from open-gripper reset with neural motion requests throughout. **Unassisted movement does not imply learned task planning.** The experiment supplies a state-triggered task sequencer, Cartesian goals and inverse kinematics. No neural-only decision about station order was evaluated. Blind generalization remains untested, physical readiness remains HOLD, and no claims are made about hardware.

[Four-way replay](../results/pi221/replay.html) · [Failure diagnosis](PI-2.2.1-diagnosis.md) · [Model card](../models/Lunaris-PI-v0.2-S/README.md) · [Locked design](../configs/recovery.json) · [Results](../results/pi221/summary.json) · [Training records](../datasets/pi221/manifest.json)

## Scope and gates

Separate seeds were locked before training for expert qualification, pilot, DAgger, screening and development. The 120 reserved blind cases were not consulted or executed. No original dataset, weight or controller was changed. C1 required 19 successes, C2–7 required 18 of 20, with zero unintended contacts and clearance failures for C7. Only qualified stages provided labels. The commitment and arm variation distributions are in recovery/design.py and configs/recovery.lock. Scenario sampling uses uniform initial XY ±.5 mm, yaw ±4°, OD 32–32.45 mm, mass 12–26 g, friction .45–.8, proportional response .98–1.02, O XY offsets ±.55 mm and simulated pad measurement noise with SD 0–.025 mm. Goals and initial offsets are randomized separately. The manipulation is dry cup handling. There is no liquid dispensing or actual weighing.

|Stage|Reset and criterion|Neural|Feedback|Hold|Mean neural seconds|
|---|---|---:|---:|---:|---:|
|C1|120 mm height with XYZ jitter ±6 mm, elevated target near 102 mm ±9 mm, within 1 mm|20/20|20/20|0/20|.468|
|C2|Open at 82 mm ±6 mm, reach cup at 50 mm within .65 mm|20/20|20/20|0/20|.713|
|C3|Artificial aligned open gripper, bilateral contact for at least 100 ms|20/20|20/20|0/20|.900|
|C4|Feedback-established R grasp, lift to 120 mm and retain|20/20|20/20|0/20|2.416|
|C5|Feedback-established elevated W grasp, carry to randomized O within 2 mm|20/20|20/20|0/20|3.876|
|C6|Feedback-established elevated O grasp, lower, seat and release within 2 mm|20/20|20/20|0/20|4.620|
|C7|Open at R with jitter, acquire, lift, transport, seat and release at D, W and O in order|20/20|20/20|0/20|20.894|

Each 20/20 gives a 95% Wilson interval of 83.9–100%, and each 0/20 gives 0–16.1%. The point thresholds were met. The sample cannot establish those population rates. Stage snapshots are separately trained. C4–6 durations include setup. Their 60 neural successes are conditional isolated skills and are never credited as unassisted episodes. All 310 runs across all roles in C4–6 used explicit setup, recorded as a tick prefix in the summary, with frame-level requests in trace. Later model samples begin after that prefix. C1–3 have artificial resets. No restoration of failed states occurred.

The [C7 ledger](../results/pi221/dev-7-goal-7-0.jsonl) covers 208,935 ticks, 41,787 decisions and 42,765 retained transport ticks. Maximum errors D .15869 mm, W .16859 mm and O .18530 mm. Peak measured slide speed .014702 m/s. Minimum sampled clearance 5.94947 mm over all phases, peak tilt .04187°. No safety intervention, unintended contact or sampled clearance violation. Feedback expert maxima were .15809, .17149 and .18480 mm. These results are not direct like-for-like v0.1-S comparisons. The new controller uses explicit intermediate objectives and a variable-duration completion test instead of relying on the old clock-driven schedule.

## Control and safety

[Environment and feedback expert](../recovery/env.py) · [Worker](../recovery/worker.py) · [Training](../recovery/train.py) · [Campaign](../recovery/sequence.py)

Corrective-v1 computes pad-center, cup and active goal geometry and uses signed, smooth feedback with pressure-command reduction when bilateral contact is present. The 17-field observation, units and model parameterization are in the model card. A common low-level controller bounds per-decision XYZ to .62 mm and half-gap to .145 mm, and changes in those increments to .09/.025 mm. Analytic IK is appropriate for the fixed upright tool. No numerical Jacobian is required. The system blends measured tool position with the previous request, integrating neural deltas into Cartesian setpoints. Target half-gap, rather than measured pad spacing, represents commanded preload. The independent guard sees every interpolated command. The policy receives the current objective and no future route, timestamps or expert requests. The sequencer chooses R→D→W→O, 32 mm D insertion and withdrawal geometry, lifting heights, opening and closing objectives and completion tests. It is significant prior engineering knowledge. The learned component approximates a separable nonlinear feedback function and is not an end-to-end autonomous planner.

The guard retains 500 Hz checks on action validity, slew, joint ranges and speeds, .06 m/s jaws, workspace, contacts, finite observations, normalized orientations and clock. The original positive pad force and unsupported retention test runs on each carry tick and while marked held. Lift acquisition checks stable bilateral contact and separation from support at its endpoint. Lowering permits reseating. A seated release requires station support, loss of bilateral contact and final 3D error ≤2 mm. The station and carry conditions now come from current skill state. R4.2-style pair screening still runs every ten ticks with 5/10 mm thresholds. This runner stops on a sampled violation immediately, earlier than the historical endpoint classifier. Unsampled collisions are not ruled out. The original safety code and staged-v1 remain unchanged.

Step logs store raw neural outputs, parameterized joint endpoints and each executed substep. Samples record the expert query separately when collecting data. On failure the runner ends and probes the terminal latch. The isolated Python worker reads NumPy weights and receives only vectors over pipes. It rejects simulator and controller imports. This separates application logic but is not an OS filesystem security boundary. Every neural development decision was recomputed from its checkpoint, with no expert query or assisted command during the scored segment. C7 used no setup prefix. No unauthorized commands executed following termination.

## Data, aggregation and ablations

35/35 independent expert qualification attempts passed. All 150 pilot demonstrations passed (24 per isolated stage plus six C7). Aggregate corrective-v1 contains 175 training episodes and 32,421 input/label pairs. The original production demonstration records lack appropriate state-dependent correction labels, so the 930 old training sequences were preserved separately and not relabeled. DAgger aggregated into the growing corrective corpus. The initial states and new learner rollouts provide off-trajectory examples. Severe disturbances and recovery from drops were not qualified.

|Round|Skill|Policy rollouts|Cumulative samples before → after|Screen before → after|
|---|---|---:|---:|---:|
|1|Reach|5/5|1133 → 1372|3/3 → 3/3|
|2|Align|5/5|3083 → 3433|3/3 → 3/3|
|3|Grasp|5/5|5803 → 6253|3/3 → 3/3|
|4|Lift|5/5|9636 → 10351|3/3 → 3/3|
|5|Transport|5/5|13837 → 14571|3/3 → 3/3|

The rounds add 2488 policy-visited samples. No expert override during learned control. Ten DAgger runs include setup. New pilot cases were added between rounds. The repeated screens show no measurable gain from aggregation and do not isolate its effect. Select the goal MLP on ties. Simpler feedback sufficed, so no additional neural chunk fits.

Across 78 screening runs the goal model passed 36/36 including repeated screens. Absolute-feature MLP passed 2/21, with seven timeouts, five contact, two workspace, two clearance, one range, one position and one velocity stop. GRU passed 16/21, four range stops and one timeout. In C7 the goal MLP passed 3/3 and each alternative passed 0/3. The 140 hold controls all timed out. Across the whole curriculum 708 attempts included 35 qualification, 150 pilot, 25 DAgger, 78 screening and 420 development runs. There were 544 completions, 148 timeouts and 16 safety stops. Counts mix skill roles and are not an autonomy rate. See [execution log](../results/pi221/log.txt).

[Offline representation comparison](../results/pi221/actions.json) uses 27,005 pilot transitions and 13,443 disjoint expert-qualification transitions. Ridge predictors from current observations and previous command yielded maximum per-arm-channel MAE about .000755 rad for absolute targets and .000756 rad for increments or velocities converted back to steps. The velocity and increment formulations are equivalent at the fixed period. The regression basis includes smooth error features, so this is an engineering ablation, not independent evidence of learned planning. Offline 1/5/10/20-step normalized Cartesian chunk errors increased with horizon (mean across components about .0031/.0183/.0365/.0680). No open-loop chunks were executed. Selected control replans every 10 ms with separate XYZ and aperture output and five independently checked steps.

## Reproduction and limitations

Development expenditure $0. Local CPU, existing twin NumPy/MuJoCo and existing /usr/bin/python3 PyTorch. About 310 summed worker seconds for the 708 recorded trials excluding training and startup. No downloads, installation, hardware, reinforcement learning, commits or pushes. R4.2 freeze HOLD.

Run the following to verify saved records. The selected tests avoid prior suites which load the blind registry.

```sh
P=../Lunaris-Lab-Robotics/.venv/twin/bin/python
"$P" -I -B -c 'import mujoco, numpy; print(mujoco.__version__,numpy.__version__)'
"$P" -B -m simulation.source
"$P" -B -m unittest tests.test_recovery tests.test_learning tests.test_pi tests.test_qualification
(cd models/Lunaris-PI-v0.2-S && shasum -a 256 -c checksums.sha256)
```

For a repeat in a separate workspace with empty results/pi221, datasets/pi221 and v0.2-S checkpoint directory, retain the original locked recovery manifest. Run recovery.audit with the twin and recovery.equivalence with /usr/bin/python3. Use recovery.run expert 1 expert, verify five successes, then recovery.run pilot 1 expert, verify pilot quality, recovery.train 1 0 with /usr/bin/python3, recovery.sequence 1 2 3 4 5 6 7 with the twin. Use Python -B -m for each module. Then run recovery.compare, recovery.summarize and recovery.movie. Never rerun into accepted ledgers.

[Replay](../results/pi221/replay.html) uses two historical and two new measured trajectories. Different cohorts, rendering schematic. The historical failed panel stops early. The new panels show the active objective and signed normalized controls. No blind evaluation or physical-proxy learning was performed. The next research question is whether the controller remains successful under separately reserved disturbances and less scripted task supervision. No such experiment was started.
