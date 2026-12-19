# PI-1.2.1 engineering decision

**PASS for bounded simulation dataset readiness under the new deterministic protocol.** PI-1.2 remains HOLD under its original gate. Its three low-friction completions (510600, 510601, 510603) and archived outcomes remain unchanged. R4.2 engineering freeze remains HOLD. No physical safety inference. Production, training and hardware work have not started.

[Original evidence checksums](pi12.sha256) cover 315 files. All previous preservation lists, source snapshot (242 hashes and Git state), both prior locks, staged-v1 code, all 100 compressed pilot payloads and their metadata verified. Three historical stops remain failures. All 20 prior tests and 26 expanded tests passed. No installations, paid computing, commits or pushes. Expenditure $0.

## Decision rules

[Locked protocol](../configs/pi121.json) · [Isolation supplement](../configs/pi121-isolation.json) · [Integrated harness](../pi121/inject.py) · [Direct checks](../pi121/boundaries.py)

A risk factor changes the likelihood of task failure. Only a measured violation with a defined trigger qualifies as a deterministic fault. Missing trigger evidence means INVALID. A triggered, reachable check without detection is a miss. A recognized violation with late or absent required action is a response failure. A higher-priority latch can stop integration before another check executes. That trial demonstrates containment but cannot qualify the masked check. Require isolated evidence for each such check.

No production monitor, controller, limit or scoring predicate changed. The bounded campaign executed 14 initial fault cases, two separately locked isolation cases, 12 positive episodes and eight friction trials. No full archive rerun was warranted. The prior 201/201 archived positives remain historical evidence. Direct tests used 504 state, command, clock and scoring predicates plus 14 quaternion probes. All 518 passed. Adjacent binary64 values, inclusive endpoints, larger excursions, repeated violations and return to bounds were exercised. Clearance resolution is .00001 mm and quaternion probes use the nearest representable accepted norm. Synthetic minima exercise only the terminal predicate. Integrated results use actual MuJoCo geometry.

## Detection and response

[First ledger](../results/pi121/faults.jsonl) · [Isolated ledger](../results/pi121/isolated.jsonl) · [Direct results](../results/pi121/boundaries.json) · [Norm results](../results/pi121/norm.json)

Time is completed 2 ms ticks. Commands were submitted before step 20. State corruptions were applied directly to integrated MuJoCo qpos or qvel before the regular post-step monitor. These test fault propagation through the environment, not spontaneous dynamics. Observation fixtures altered the encoder or timestamp before validation. Contact, release and clearance used pre-integration cup displacements. The harness never writes diagnostic flags. It records actual values independently of the return reason. Each terminal received two further attempted steps. All 32 were rejected with unchanged time, controls, positions and velocities.

|Fixture|Injection tick|First observable|Response tick|Termination tick|
|---|---:|---:|---:|---:|
|NaN, infinity, slew, absolute range|19|19|19|19|
|Jaw transient, persistent jaw, arm speed, joint position, workspace|20|20|20|20|
|Wrong station penetration|19|20|20|20|
|Stale timestamp and NaN encoder|20|20|20|20|
|Isolated retention loss|1380|1381|1381|1381|
|Isolated clearance pulse|11150|11151|11151 sample|11160 rejection|

The four invalid commands never reached actuators. The persistent jaw case latched on its first violating sample, so no second hazardous step was taken. Repetition was exercised directly at the predicate layer.

**Two raw expected-reason mismatches are preserved.** The initial ledger reports 12 PASS and two MISS because the automated matcher checks for one exact reason. Both faults occurred. The first carry displacement also unloaded the preloaded jaws, producing approximately −.138 m/s. The velocity guard stopped tick 1381 before retention ran. The first clearance pulse placed the center at .024961 m, below the .03 m workspace limit. Workspace stopped tick 11151 before the scorer ran. These two attempts are invalid for isolating their intended monitors. Neither was an uncontained fault. The supplemental protocol retained the same deadlines and limits and consumed one isolation fixture per masked result. No failed monitor was retried.

The unloaded-jaw fixture independently showed no supporting pad contacts during carry and terminated for retention. Moving the cup over inactive W produced 2.99346 mm separation against the 5 mm minimum, independently estimated at 3.00000 mm from the geometry. The scorer stored that minimum on the sampled tick. The fixture restored the undisturbed trajectory after one sample. The clearance classification became available only at terminal scoring, nine ticks (18 ms) later. This is an episode rejection, not an immediate collision interlock. Clearance sampling every ten ticks can miss shorter excursions. For earlier samples rejection may take much longer. Zero missing inductions, two masked initial checks, 14 isolated expected responses, zero unresolved misses and zero late required responses.

## Positive and sensitivity evidence

[Per-episode results](../results/pi121/cases.jsonl)

|Positive group|Success|Worst 3D error mm|
|---|---:|---:|
|Nominal|4/4|.804571|
|Operating|4/4|.878778|
|Geometry|4/4|.811633|

Peak slide speed .037487 m/s, 2250 bilateral carry ticks per success, no unintended contacts, clearance flags or interventions. All completed in 22.32 s. Strict measured cap .06 m/s and staged-v1 are unchanged.

|Pad friction|Completion|Worst placement mm|Maximum within-carry relative displacement mm|
|---|---:|---:|---:|
|.05|0/2|Unavailable|No carry reached|
|.10|2/2|.677922|.051867|
|.30|2/2|.794327|.053550|
|.80|2/2|.790606|.053558|

Two paired seed blocks use 30 g cups. Both .05 trials stopped at tick 1088 on jaw speed near .138 m/s. Contact points were recorded up to termination. The other six retained bilateral grasp throughout all carries without unintended contacts or clearance violations. Slip proxy is maximum change in cup center expressed in the gripper frame from the first tick of each carry. It includes compliance and excludes preload and lift before carry. Two blocks do not establish a reliability rate or physical envelope.

## Production boundary and verification

[Final PI-1.3 specification](pi13-final.md) · [Contract](../results/pi121/contract.json) · [Tests](../tests/test_pi121.py)

Readiness covers the existing attempt budget, not fulfillment of the original success quotas. Approximately 275 GiB free. The metadata validator exercised synthetic restart, duplicate, terminal, split, version and storage failures. No new production episode was written.

Run from the PI root. The suite rechecks saved evidence and direct probes. For a fresh simulation replay use a disposable copy with results/pi121 empty and existing locks intact. Run pi121.positive, pi121.inject, pi121.isolated run, pi121.boundaries, pi121.norm and pi121.readiness as Python modules in that order. The supplement verifies the exact first ledger hash. Never regenerate locks to accommodate drift. Outputs use exclusive creation.

```sh
P=../Lunaris-Lab-Robotics/.venv/twin/bin/python
shasum -a 256 -c docs/pi01.sha256 docs/pi02.sha256 docs/pi11.sha256 docs/pi12.sha256
"$P" -B -m simulation.source
"$P" -B -m unittest discover -v
"$P" -B -m pi12.budget
```
