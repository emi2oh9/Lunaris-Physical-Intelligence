# First state-based cloning campaign

PI-1.3 PASS · PI-2.0 PASS · PI-2.1 PASS for training · **PI-2.2 HOLD for control**. Independent generalization untested. R4.2 physical engineering HOLD remains in force.

[Production verification](PI-1.3.md) · [Model card](../models/Lunaris-PI-v0.1-S/README.md) · [Curves](../results/pi21/curves.svg) · [Validation replay](../results/pi22/replay.html)

## Infrastructure

2,075,760 training and 412,920 validation samples, 819 MiB derived arrays separate from raw 500 Hz data. One array per complete episode, memory mapped. The twin interpreter only handles simulation and conversion. Local CPython 3.9.6 used existing user packages and isolated -I workers with explicit import paths. No installation. An initial shell MPS probe reported unavailable. The isolated runtime reported available. All fits used CPU for consistency. The outer sandbox denied nested sandbox setup. Launching the restricted child from an authorized coordinator succeeded. The OpenMP runtime warned about temporary files. Initial NumPy matrix products raised floating-point warnings, so statistics and linear baseline were recomputed with explicit einsum before any fit. The subsequent pass completed without those numerical warnings.

Training and validation workers checked nine forbidden paths each, including blind definitions, diagnostic and trajectory files and the opposite partition. The prediction worker checked eight paths and denied the statistics archive containing the open-loop baseline. Only exported model parameters and allowed state vectors were needed for inference. The trusted coordinator, which operates the simulation and its phase-dependent safety and scoring rules, can read protected files. The sandbox checks cover this runtime and trusted code, not hostile processes. Neither absolute time nor phase reaches the neural worker. No legacy or blind evaluation. No training on validation.

## Training

[Preregistered experiment budget](../results/pi20/budget.md) · [Training logs](../results/pi21/train/) · [Validation logs](../results/pi21/validation/)

Smoke used one training and two validation episodes, scaled losses .09333/.07307. Full training used 27 total epochs, 21.18 summed training epoch seconds plus 19.14 validation seconds excluding startup and conversion. Smoke added .10 s. Feature conversion took 19.11 s. Maximum observed pre-clip gradient norm .102 including smoke, with no nonfinite losses. Each training epoch performed 214,272 examples including repeated episodes across epochs.

|Variant|Epochs trained|Selected epoch (zero-based)|Train scaled MSE|Validation scaled MSE|Training s|
|---|---:|---:|---:|---:|---:|
|State|8|6|.001271|.001384|4.13|
|History|5|3|.000771|.000661|3.95|
|Window|14|13|.0000243|.0000289|13.11|

Window uses tenfold output scales, so losses are not directly comparable. Validation absolute errors below use microradians for five arm channels and micrometres for the two slides, in actuator order. Mean and linear predict one-step increments under teacher forcing. Sequence replays the first training episode. The deterministic expert generated labels.

|Predictor|Pan|Lift|Elbow|Flex|Roll|Left|Right|
|---|---:|---:|---:|---:|---:|---:|---:|
|State|8.57|15.80|14.22|17.86|.27|6.49|6.46|
|History|13.08|26.50|29.09|33.30|.56|2.28|2.08|
|Window|60.80|117.78|118.33|132.71|1.93|8.56|8.68|
|Mean|1095|1706|2428|2774|.095|24.19|24.19|
|Linear|2.17|5.77|5.70|6.61|.18|9.34|9.34|
|Sequence|840.29|0|0|0|0|0|0|

## Independent rollouts

[Primary results](../results/pi22/development.jsonl) · [Bounded diagnostics](../results/pi22/robust.jsonl)

Five validation seeds 200015, 200055, 200095, 200135 and 200175 per predictor plus one scheduled +0.2 mm Y disturbance at 0.8 s on 200016. The last case is not a disturbance test if stopped earlier. The table shows actual injection. Interventions cover all six attempts. Mean median and largest per-run p95 latency include pipe overhead for learned inference.

|Controller|Unperturbed|Disturbance applied and outcome|Terminal reasons|Latency ms median / p95|
|---|---:|---|---|---|
|State|0/5|Yes, stopped|5 slew, 1 range|.082 / .117|
|History|0/5|No|2 contact, 2 range, 1 velocity, 1 slew|.076 / .105|
|Window|0/5|No|5 slew, 1 velocity|.072 / .099|
|Mean|0/5|Yes, stopped|6 contact|—|
|Linear|0/5|No|6 range|—|
|Recorded sequence|5/5|Yes, success|6 PASS|—|
|staged-v1|5/5|Yes, success|6 PASS|—|

95% Wilson intervals on five unperturbed scenarios are 0–43.4% for 0/5 and 56.6–100% for 5/5. These are small, fixed development samples, not independent estimates of reliability. The single perturbation per variant cannot establish recovery. Successful baselines took 22.32 s. Worst checkpoint error was 1.0684 mm for replay and 1.0353 mm for staged-v1. No successful baseline had unintended contacts or clearance flags.

The additional feature-conditioning diagnostic reused three validation cases and the disturbance case for each variant. No retraining. State stopped four times on range, history four on velocity, window three on velocity and once on slew. Only state and history reached the disturbance. No completions in 12 attempts. These are repeated scenarios, not extra independent evidence. Across all 30 neural attempts, 12 slew, 7 command range, 9 velocity and 2 contact stops. Two history runs registered both pads but neither lifted the cup above 80 mm. No network completed grasp retention, dispensing, weighing or output placement. Worst learned duration 1.824 s. Learned placement and final clearance scores are unavailable, never credited as zero. The scorer checks clearance every ten physics ticks and rejects at episode end. It cannot guarantee continuous collision prevention. All 54 rollouts rejected the post-terminal step probe. No guard exceptions or relaxed limits.

## Interpretation and roadmap

A [training-state search](../results/pi20/ambiguity.json) found 26 near matches more than 50 decisions apart in a single demonstration, under .2 standardized Euclidean distance, with scaled action differences up to 1.70. This suggests local ambiguity without proving identical observations require conflicting commands. The six identical time-aligned channels across validation and successful open-loop baseline indicate little supervision for corrective behavior. A policy can minimize supervised error by continuing measured velocity or relying on previous commands. It sees prior expert anchors offline and prior predictions during execution. Even small initial deviations can move velocities outside the narrow demonstration distribution and feed back into later commands. A 10 ms ramp adds tracking delay. Changing causal history and initial conditioning did not fix this. Inference latency alone is unlikely to explain early stops. The experiment does not establish one unique cause.

The 4/5 validation gate failed. No blind model freeze, blind execution or generalization claim. A successful learned transfer visualization is unavailable. The local HTML uses forward kinematics on recorded states at approximately 50 display frames per simulated second. It shows the actual history controller's contact stop and expert completion with schematic geometry. JavaScript syntax was checked, without an interactive browser test.

Next proposal, subject to separate authorization, is a PI-2.2 recovery study. First quantify one-step versus multi-step drift, compare controller anchoring and decision rates on validation, then design bounded supervised recovery examples with genuine state-dependent corrections. Require stable grasp and lift before expanding to multi-station tasks. Preserve the blind groups. **PI-2.3 proposal** after independent state control succeeds: train a separate 22-feature physical-proxy variant using encoder-like signals and known goals only, qualify causal estimation, noise, delay and missing samples in simulation, and compare against the 36-feature model. No hardware, camera learning or reinforcement learning.

## Reproduction

Use a separate output copy for retraining to preserve the original checkpoints. The local runtime must allow the coordinator to create restricted macOS children. Never disable isolation to work around a launch failure.

```sh
P=../Lunaris-Lab-Robotics/.venv/twin/bin/python
"$P" -B -m unittest discover
"$P" -B -m simulation.source
(cd models/Lunaris-PI-v0.1-S && shasum -a 256 -c checksums.sha256)
# In a separate reproduction copy with empty PI-2 result directories
mkdir -p results/pi20 results/pi21/train results/pi21/validation results/pi22
"$P" -B -m learning.prepare
"$P" -B -m learning.gate
"$P" -B -m learning.ambiguity
"$P" -B -m learning.experiment smoke
"$P" -B -m learning.experiment state history window
"$P" -B -m learning.export
"$P" -B -m learning.rollout
"$P" -B -m learning.recheck
"$P" -B -m learning.movie
```
