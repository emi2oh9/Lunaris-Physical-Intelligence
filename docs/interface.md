# Transfer v1

Use environments.transfer.Transfer(). reset(seed=1) returns (observation, info). step(action) returns (observation, reward, terminated, truncated, info). Reward is 1 only on terminal task success. The fixed horizon ends after 11,160 steps (22.32 s), with no truncation. Use emergency_stop() for immediate latching between steps. A new reset constructs independent data, checks the initial state and clears history. A failed reset leaves stepping disabled.

## Absolute position commands

One finite numeric vector of length seven per 2 ms MuJoCo step (500 Hz). These are joint-local position setpoints in model axis directions. Bounds intersect actuator and joint limits.

| Index | Joint and actuator | Unit | Inclusive interval |
|---|---|---|---|
|0|shoulder_pan|rad|[-1.91986, 1.91986]|
|1|shoulder_lift|rad|[-1.7453293, 1.7453293]|
|2|elbow_flex|rad|[-1.69, 1.69]|
|3|wrist_flex|rad|[-1.65806, 1.65806]|
|4|wrist_roll|rad|[-2.7438473, 2.8412063]|
|5|left|m|[.012, .026]|
|6|right|m|[.012, .026]|

Slides open along local −X and +X respectively. Expert half-gaps are .023 open and .014 closed. Each change from reset q or the last accepted command is limited to .003 rad or .00012 m. Measured limits are 1.5 rad/s and .06 m/s. These research limits allow margin over observed seed 1 peaks of .857 rad/s and .0375 m/s and command changes below .001713 rad and .000075 m.

The tool body origin and cup center must each stay inside world XYZ [ .02, .24 ], [−.20, .05], [.03, .20] m. This box surrounds the observed trajectory. Only cup contact with a pad or the phase's designated support is allowed. Input failures terminate before integration with executed null. State, contact or solver failures terminate after the offending step with its executed command. No automatic retries. Sampled clearance is a separate scoring rule. These checks cannot guarantee swept-volume safety or prevent a first collision.

## Observations and records

All poses are seven numbers in the right-handed MuJoCo world frame, XYZ metres then unit quaternion WXYZ rotating local to world, +Z up. time is simulator seconds, phase is the next zero-based plan segment (last segment at completion).

- sensor.q and sensor.dq are seven encoder-like positions and velocities in command order and units per second for velocities. sensor.gap is the sum of the two slide coordinates in metres. sensor.target is the commanded cup center at Z=.05 m, with identity as an upright reference. D, W and O are goals through phases 10, 20 and 28 respectively. Yaw is unscored. These fields assume ideal sensing and known task geometry.
- privileged.tool and privileged.cup are exact gripper body and cup poses at integrated q. privileged.contacts lists pairs of integer geometry IDs in candidate.xml model order from the last solver evaluation, including repeated points. Reset uses initial forward contacts. The solver evaluates contacts before integrating the returned state. R4.2 scoring preserves this timing and uses the original cached poses.
- datasets/smoke.jsonl.gz contains UTF-8 JSON lines. The first stores config, source manifest SHA-256 and reset observation. Each following line stores executed, resulting observation, reason (null while running), success and terminal metrics on natural completion. Pair the preceding observation with the current executed command. Emergency stop returns a separate status to the caller.

Future policy runners must pass only copied sensor inputs and task context to a policy and route proposals through Transfer.step. Keep model and data private to the runner. Python object privacy is not a security sandbox. Isolate untrusted code before integrating it. No physical safety certification is implied.
