# PI-2.2.2 | Blind generalization and learned control

**Lunaris-PI-v0.2-S completed 120/120 reserved simulations. Learned advantage over conventional feedback is NOT DEMONSTRATED.** PD, the corrective expert and staged-v1 also completed every case. The controller learned a smooth saturating motion law. A programmed sequencer supplies the scientific task order and intermediate objectives.

[Matched replay](../results/pi222/replay.html) · [Model card](../models/Lunaris-PI-v0.2-S/PI-2.2.2.md) · [Development results](../results/pi222/development-summary.json) · [Blind results](../results/pi222/blind-summary.json)

| Decision | Verdict | Evidence |
|---|---|---|
| Model integrity | PASS | Source snapshot, preservation lists, checkpoint hashes and frozen inference arithmetic agree |
| Conventional benchmarking | PASS | Matched starts, six requested controllers and a pilot-only ablation |
| Simulated robustness | PASS | 12/12 ordinary against 11/12 required, zero stops, 12/12 descriptive stress |
| Blind generalization | PASS | All four primary groups exceed their thresholds, safety gates met |
| Simulation safety qualification | PASS | Strict limits active, two development range stops, all terminal probes blocked |

These decisions apply to the evaluated simulator and protocol. R4.2 physical engineering remains **HOLD**. No hardware, paid services, installations, commits or pushes. Additional expenditure **$0**.

## What was frozen

[Candidate manifest](../results/pi222/candidate.json) covers the goal-7-0 weights, preprocessing, learned function, action conversion, sequencer, IK, collision and safety checks, environment, source manifest and historical checkpoints. Python 3.12.16, NumPy 2.5.5 and MuJoCo 4.2.0 ran locally on arm64. The original checkpoint was never retrained. Selected v0.1-S exports were checked against saved epochs, archived parameter arrays for finiteness and v0.2-S exports against their metadata. Historical checksums establish consistency with local records, not independent provenance.

| Artifact | SHA-256 |
|---|---|
| Selected NPZ | 4679ec9b25869c9a5f4abd099aa5261044890f5f8b9d55fa268634869369d6ba |
| Candidate manifest | 8662d5c512dff3127b7cf0e7bd088808c77d28bdf721b0ec4783914401272b96 |
| Frozen protocol including evaluator | 9aa86ceecd926a00884165149800a8a5193e543bde51ad336222208528d2d7d6 |
| Original canonical registry | 6a5b47e93e9aa1c9d65186d03ced59f27fd618452b56c301f1e96694c4d2d7cd |

The [protocol](../results/pi222/protocol.json) preceded opening. The [disclosure record](../results/pi222/disclosure.json) covers all 120 original definitions. The opener checked registry code, group sizes, unique seeds and disjoint PI-2.2.1 and development seeds. The full historical suite that reads the registry ran after disclosure. No blind tuning, model selection or retries. A fresh isolated Python interpreter loaded NumPy and frozen weights per neural episode. It received finite 17-value vectors and checked for simulator and expert imports. This is process separation with trusted code, without OS-level denial of file access. All 120 scenarios are now disclosed and retired from independent validation of future revisions.

## Matched controller design

Each feedback controller had the same goals, IK, scenario and initial qpos. The host uses privileged cup pose, contacts and support for R pickup, D dispensing station, W weighing station and O output. These are transfers without simulated liquid handling or scientific measurements. The 100 Hz servo sees XYZ blended from 60% cached pad midpoint (one physics tick behind) and 40% setpoint, plus commanded half-gap. The neural policy uses only the current four goal errors divided by 5, 5, 5 and 0.95 mm, then training RMS. It has no trajectory, clock, contact branch or expert fallback.

PI-2.2.2 P clips these scaled errors at ±1. PD first subtracts 0.20 times the measured change divided by the per-axis step limits. The corrective expert applies tanh and reduces closure to 70% during bilateral contact. Hold requests zero motion. Feedback steps are capped at 0.62 mm XYZ and 0.145 mm half-gap per decision, with changes capped at 0.09 and 0.025 mm. Analytical IK yields five hinge and two slide targets, interpolated over five guarded ticks. The R4.2 pan survey residual is accounted for at the command interface. Original encoder noise remains in radians on the auxiliary channel. The privileged controller does not depend on those encoders, so this benchmark gives limited evidence about sensor uncertainty.

Staged-v1 uses its scheduled reference, its own phases, closure shaping and scoring with the same simulation guards and 2 mm release test. Its schedule, grip windows and scoring times differ. It was omitted for six incompatible development starts or sensing cases. The recorded staged compute timer covers shaping alone. Neural latency includes process communication. Whole-episode timing also reflects simulator and host load.

## Development and robustness

[Original registration](../results/pi222/development.json) and [infrastructure amendment](../results/pi222/development-v2.json) preserve the original thresholds. An encoder-noise field mismatch interrupted the first launch before staged stepping. Eighteen surviving traces under interrupted matched the rerun byte for byte after decompression. A launcher attempt failed before simulation during process startup. The corrected run persisted per-job metadata. The [162 unique results](../results/pi222/development/ledger.jsonl) count each case once. No threshold changes.

Ordinary seeds 440000–440011 varied cup XY ±0.5 mm, yaw ±4°, output XY ±0.55 mm, diameter 32–32.45 mm, mass 12–26 g, friction 0.45–0.8, response 0.98–1.02, pan and calibration, and pad noise SD up to 0.025 mm. Stress pairs 440012–440023 tested arm offsets ±(12,−10,8) mm, cup and output shifts with 13° yaw and 32.8 mm diameter, 0.18 mm sensing noise with 30 or 60 ms delay, 30 g with friction 0.05 or 0.15 and ±9% response, ±0.04 m/s cup X velocity impulses at carry tick 101, then combined perturbations. Delay applies to the servo vector. Guards remain current.

| Controller | Ordinary | Stress | Worst placement¹ mm | Alignment mm | Time s | RMS m/s² | Overshoot mm | Decision µs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Neural | 12/12 | 12/12 | .18186 | .3148 | 20.925 | .14813 | .02945 | 149.52 |
| P | 12/12 | 11/12 | .18545 | .3082 | 20.231 | .16707 | .02929 | 4.87 |
| PD | 12/12 | 11/12 | .18347 | .3513 | 21.082 | .16137 | .02976 | 6.92 |
| Corrective | 12/12 | 12/12 | .18393 | .3272 | 21.000 | .14953 | .02979 | 3.44 |
| Pilot only | 12/12 | 12/12 | .18220 | .3134 | 20.921 | .14817 | .02942 | 148.18 |
| Staged | 12/12 | 5/6 | .54464 | .4676 | 22.320 | .10651 | .08598 | .35 |
| Hold | 0/12 | 0/12 | — | — | — | — | — | .57 |

¹ Ordinary successful-run means of each episode's largest D/W/O error, largest 3D close-entry misalignment, duration, per-coordinate TCP second-difference RMS at 10 ms and largest projected subgoal overshoot. Decision cost averages episode medians over ordinary attempts. Overshoot is sensitive to short goal directions. Wilson 95% intervals are 75.75–100% for 12/12, 64.61–98.51% for 11/12, 43.65–96.99% for 5/6 and 0–24.25% for 0/12. Stress pairs are diagnostic, too small to estimate everyday reliability.

All 24 hold attempts timed out. Staged missed output at 2.283 mm on 440014. P and PD stopped on command range in combined 440022. Both recovered from the two isolated pushes, as did neural, corrective, pilot-only and staged. No attribution to the impulse alone is justified in the combined case. Neural maximum development error was 0.26117 mm rounded upward. Ordinary paired exact two-sided McNemar p=1 against both P and PD. P finished faster and used less compute. Neural acceleration RMS was lower than P and PD. The preregistered superiority criterion required p<0.05 versus both on ordinary completion without safety loss. Neither these descriptive tradeoffs nor equal observed success establish statistical superiority or equivalence.

## What learning contributed

[Response measurements](../results/pi222/response.json) show the bias-free 1–24–1 shared tanh network approximates the corrective law. The function is odd, zero at zero, with normalized slope 0.95306. Before slew limiting the local requested increment per mm is 0.11818 for XYZ and 0.14547 for half-gap. Outputs at scaled errors 0.1, 1 and 5 were 0.0950, 0.7319 and 0.9972. It reached 95% at 2.10 (10.5 mm or 1.995 mm). All 50,001 sampled derivatives on [0,50] were positive. Maximum deviation from tanh was 0.02996. Absolute training maxima were 15.82, 15.53, 14.85 and 9.47. Saturation beyond those bounds is a function probe, without evidence of safe recovery at arbitrary errors.

The [pilot-only checkpoint](../results/pi222/no-aggregation/goal-7-0.json) used the same seed 1391, architecture and update budget, with training RMS recomputed on 150 pilots (29,933 labels). Removing 2,488 aggregated labels reduced the selected training set from 32,421. On 41,970 historical development expert states the selected XYZ/gap normalized MAEs were .00215/.00207/.00328/.00878 versus .00212/.00204/.00323/.00879. Largest jaw discrepancy was .278, consistent with the teacher's contact branch unavailable to the shared error function. Both completed 24/24 new development cases. One seed and ceiling performance leave DAgger's incremental benefit unresolved.

## Blind campaign

[All 600 records](../results/pi222/blind/ledger.jsonl) include trace filenames and hashes, outcomes, reason, grasp, lift, errors, retention ticks, safety and timings. Each matched initial state and trace digest was rechecked. Every neural episode achieved grasp, lift and all three placements. The table gives neural maxima and mean simulation time. Intervals are two-sided Wilson 95%.

| Group | Success | Interval | Required | Error mm | Tilt ° | Jaw m/s | Time s |
|---|---|---|---|---:|---:|---:|---:|
| Nominal | 20/20 | 83.89–100% | 19 | .18326 | .04150 | .01467 | 20.924 |
| Object | 20/20 | 83.89–100% | 18 | .18400 | .03659 | .01468 | 20.925 |
| Target | 20/20 | 83.89–100% | 18 | .18385 | .04155 | .01467 | 20.905 |
| Geometry | 20/20 | 83.89–100% | 16 | .18318 | .05704 | .01467 | 20.924 |
| Combined | 20/20 | 83.89–100% | descriptive | .19185 | .05208 | .01471 | 20.925 |
| OOD stress | 20/20 | 83.89–100% | descriptive | .34450 | .76694 | .04693 | 20.928 |

Neural, PD, corrective and staged each completed 120/120 (96.90–100% pooled descriptive interval). P completed 119/120 (95.43–99.85%), with 19/20 OOD (76.39–99.11%) and a lift W timeout on 610515. The lone discordance gives exact p=1. Groups share a simulator and structured sampling. The original unfamiliar ranges include object X 0.7–1.1 mm, output X 0.8–1.3 mm and diameter 32.55–32.8 mm. OOD combines yaw 10–15° and friction 0.1–0.2. Small shifts and 20 cases per group cannot establish industrial reliability.

Neural station maxima D/W/O were 0.16679/0.18271/0.34450 mm. Retention checks covered 256,485 neural carry ticks. No blind safety stops. Across 762 unique runs there were zero unintended contacts, sampled clearance violations, expert overrides of independent policies or unauthorized advances. Each terminal probe checked unchanged time, pose and actuator control. Safety checks run at 500 Hz with the strict 0.06 m/s jaw limit. Clearance is sampled every ten ticks, leaving gaps between checks. The minimum sampled neural blind clearance was 5.92708 mm.

A retrospective audit independently reconstructed raw commands from recorded goals, previous pad positions and integrated setpoints. It then checked IK and all five guarded commands per decision including calibration. Maximum discrepancies were zero across 251,058 decisions and 1,255,290 commands. This verifies the recorded command path given the goals. It does not establish learned goal selection.

Blind neural group mean median decision costs ranged from 123 to 143 µs. Worst episode p95 was 2.016 ms rounded upward and maximum call 53.065 ms. The simulation waits during inference, so a 10 ms wall-clock deadline remains unqualified. Development and blind campaigns took approximately 76 and 338 wall seconds respectively (474 and 2,168 summed worker seconds). Results occupy about 698 MiB locally.

## Read-only verification

Run from the PI project. The replay opens directly in a browser. It uses forward kinematics at 40 ms intervals with a final frame, schematic geometry, final placement summaries and observed outcomes. The two failures shown belong to comparison controllers. Never rerun the blind opener for model selection.

```sh
P=../Lunaris-Lab-Robotics/.venv/twin/bin/python
"$P" -B -m simulation.source
shasum -a 256 -c docs/pi01.sha256 docs/pi02.sha256 docs/pi11.sha256 docs/pi12.sha256
(cd models/Lunaris-PI-v0.1-S && shasum -a 256 -c checksums.sha256)
(cd models/Lunaris-PI-v0.2-S && shasum -a 256 -c checksums.sha256)
"$P" -B -m unittest discover
"$P" -B -m benchmark222.verify_actions
```

44/44 tests passed. The replay JavaScript also ran through all three selections using a Node canvas stub. Pixel appearance was not browser-verified.

## Proposed follow-up only

**PI-2.3** would replace cached pad and exact cup poses incrementally with encoder-based forward kinematics, calibrated object estimates, uncertainty and age indicators. Separate estimator validation from servo comparison. Preregister dropouts, drift, delay, abstention and matched PD controls on fresh simulation seeds. Keep privileged truth solely for scoring and independent safety.

**PI-2.4** would compare a causal skill selector with the existing programmed sequence while freezing the motion law. Restrict proposals to a protocol graph with verified preconditions, permitted station transitions, bounded retry counts and terminal abstention. Score sequencing errors, safety vetoes, unassisted completion and recovery on a newly locked cohort. Neither track has begun.
