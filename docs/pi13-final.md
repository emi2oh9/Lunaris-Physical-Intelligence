# PI-1.3 production specification

Release identity **PI13-staged-v1-strict-500**. [Eligibility and provenance](../results/pi121/contract.json) bind the original row hashes, source manifest, staged-v1 implementation and strict guard. Keep the original [pilot format](pi11-spec.md), 500 Hz physics, checks and lossless recording. Change controller metadata and root to the new version. Require the locked hash at reservation, publication, resume and ingestion. Only call staged-v1 through Controlled.step. Do not enable Monitor's experimental rule. Terminal clearance failure disqualifies a record even with no early intervention.

## Scope and sufficiency

|Partition|Historical attempts|Remaining maximum|Use|
|---|---:|---:|---|
|Training|70|930|Development only|
|Validation|15|185|Model selection only|
|Legacy held-out|15|185|Separate research evaluation|

These 1300 slots are the unspent portion of the original 1400. Preserve split and group, draw once per ID, never blend pilot trajectories into this release. The 120 additional blind cases remain entirely outside the production contract. No blind outputs exist. Eligibility metadata and checksums are administrative inputs, never features. Retain the PI-1.2 separate coordinator and restricted child process protocol. Recheck actual access denial before any learning job. Current verification covers distinct seeds and group allocation, preserved probe implementation and prior probe result. No new training process was launched. Files on a shared account remain accessible outside that boundary.

**930 attempts cannot deliver 1000 successes.** They can support a smaller exploratory learning-curve study if explicitly scoped that way. Learning efficacy cannot be inferred from demonstration count. Use nested episode groups, a fixed validation set and uncertainty intervals, with no use of blind results for model choice. For the existing 1000/200/200 targets, propose separate authorization for up to **150/40/40 additional attempts**, respectively, with fresh groups, disjoint seeds and the same distribution by split. That would provide caps of 1080/225/225 and allow 80/25/25 failures before missing targets. This is a planning margin, not a forecast. Freeze the extension manifest and stopping rule before execution. No extension is currently reserved or approved.

## Journal and budget

Use one coordinator and a durable append-only journal. Before each attempt validate the contract, disk and remaining budget. Reserve the ID and fsync before stepping. Write to a per-ID temporary directory, incrementally compress JSONL and retain attempted actions, executed actions, interventions and termination. Publish by atomic rename and journal the terminal record with payload SHA-256. Reconcile a published but unjournaled terminal by checking its hash and metadata. Never rerun a completed ID. Quarantine inconsistent state. On a verified infrastructure interruption retain the partial, append interrupted and restart at reset under the same reservation, seed and version. Count interruptions separately. Never restart a task failure. No automatic replacement. The metadata state machine and capacity checks are tested on synthetic data. Actual filesystem restart was tested in the pilot. Verify the assembled production writer with a disposable interrupted shard before authorizing volume.

Cap all release files including partials at 12 GiB. Maintain at least 20 GiB free after each write, reserving headroom for all concurrent workers. At 5.292 MB per complete historical episode 1300 attempts project to 6.88 GB before overhead. Recheck before launch and between shards. Halt on capacity, version, provenance, integrity or unexpected safety failures.

Only export complete 11160-step R4.2 passes with zero interventions and verified schema, timing, hash, split and group. Quarantine failed and incomplete records. Check duplicates by ID, configuration and payload. Report success and exclusion counts over every attempt by group and parameter, including differences between attempted and retained distributions. Do not report successful-only metrics as unconditional. An episode-level selection effect remains possible.
