# PI-1.2 production decision

**HOLD.** The controller resolved both development spikes and cleared the representative strict-limit screen. Three preregistered low-friction negatives completed under staged-v1, so the full Path A gate failed. Path B produced five clean recoveries of ten required, with incomplete negative rejection as well. The experimental allowance remains unqualified. Keep .06 m/s, original policy interface and R4.2 HOLD. These are simulation findings only.

## Preservation and protocol

[272-file PI-1.1 preservation manifest](pi11.sha256) verified after testing. The 242 source hashes, Git state, PI-0.1 and PI-0.2 hashes, locked 1400 definitions, 100 compressed pilot files and metadata including three failures matched. Only training 100051/100052 informed development. 300014 received integrity verification only. Original 16 tests and expanded 20-test suite passed. No production generation, learning, hardware, installations, commits or pushes. Development cost $0.

[Root cause and candidate analysis](pi12-cause.md) · [Locked protocol](../configs/pi12.json) · [SHA-256](../configs/pi12.lock) · [Source](../pi12/control.py)

The development phase used 20 short diagnostic runs (ten configurations per case) and 12 full-task attempts across six versions. Strict, kv12, ramp240, ramp300, stage and staged-v1 completed respectively 0, 1, 1, 2, 2 and 2 of two attempts. All five stops were velocity interventions. The diagnostic windows include deliberate perturbations and are excluded from task rates. No extension to the locked 410-run campaign. Seven workers took 131.83 s elapsed. The 25-repeat shape-only microbenchmark measured median CPU times of 2.727 ms for copying one full episode's commands and 4.569 ms with shaping, about 1.84 ms extra per episode. End-to-end timing includes variable load and early exits.

## Complete regression

[Archive results](../results/pi12/archive.jsonl) · [Per-ID signed differences](../results/pi12/comparison.json) · [Original ledger](../results/ledger.jsonl)

All 201 original positives passed. Four original failures stopped on slew at attempt 1 (165, 166, 173, 174), and 169 stopped on velocity at tick 1081. These guarded terminations differ from archived full diagnostic trajectories. The five failures remain failures. Maximum successful jaw speed .0429633 m/s. All successes finished in 22.32 s with bilateral retention, no unintended points and no clearance violations.

|Group|Staged passes|Original max mm, positive groups|Staged max mm, successes|
|---|---:|---:|---:|
|Nominal|100/100|1.113101|1.113503|
|Operating|64/64|1.103785|1.099962|
|Sensitivity|32/32|1.065798|1.070397|
|Calibration|2/4|—|.642414|
|Stress|3/6|—|.581502|

## Independent comparisons

[All 204 attempts](../results/pi12/fresh.jsonl) · [Audit summary](../results/pi12/summary.json)

|Group|Original strict|Original experimental|Staged strict|
|---|---:|---:|---:|
|Targeted discovery|10/12|12/12|12/12|
|Nominal|8/8|8/8|8/8|
|Operating|7/8|8/8|8/8|
|Independent qualification|22/24|24/24|24/24|
|Boundary|8/8|8/8|8/8|
|Bias controls|0/4|0/4|0/4|
|Low-friction controls|2/4|2/4|3/4|

Counts are completed manipulations, including unexpected control completions. The 48 ordinary and boundary comparisons produced 45, 48 and 48 completions. Respective worst successful placements were 1.263116, 1.263116 and 1.268583 mm. Staged-v1 peaked at .051587 m/s on that set. No ordinary rate estimate includes discovery or controls. The original strict velocity stops were 510002, 510003, 510204, 510300 and 510310. All five passed with the experimental allowance and with staged-v1 under strict enforcement. Two came from discovery. Even including those two, the experimental evidence is insufficient.

All modes rejected 510500–510503 on slew. Low-friction 510602 stopped on contact in all modes. 510603 stopped on contact in the original modes but completed staged. 510600 and 510601 completed in all modes. I assumed reducing friction alone near .05 with 29–30 g would force a failure. That assumption was unsupported. The cases lacked the complete R4.2 stress combination, including delayed feedback. The results show low friction alone did not reliably induce the intended fault. They do not show a missed guard violation. The audit field regressions flags failed gate expectations, including these three unexpected successes. No threshold or case was reclassified after execution.

## Next decision

Before production, separately authorize a new negative-control qualification. Use controlled, verifiable fault injection with independent seeds for velocity, contact and retention, and keep stochastic friction sensitivity separate. Freeze expected intervention timing before running. Require correct detections and no new positive-case loss. Retain these failed gate results. [PI-1.3 production budgets and process isolation](pi13-plan.md) remain conditional. The isolation probe succeeded with the revised macOS profile after nested sandbox setup failed. No blind outcomes exist.

## Reproduction

Run in the PI root with the existing twin interpreter. The campaign command resumes a valid prefix. It skips complete ledgers. To recompute without replacing evidence use a separate working copy with the same locked files and an empty results/pi12 directory. Never rerun the lock generator against an existing lock. For a fresh output directory also run pi12.trace, pi12.dev and pi12.timing before the audit.

```sh
P=../Lunaris-Lab-Robotics/.venv/twin/bin/python
shasum -a 256 -c docs/pi01.sha256 docs/pi02.sha256 docs/pi11.sha256
"$P" -B -m simulation.source
"$P" -B -m pi12.campaign
"$P" -B -m pi12.audit
"$P" -B -m pi12.budget
"$P" -B -m unittest discover -v
```
