# Experiment design

The original study plan below was written before implementation and collection. It describes proposed controls and arms, not a claim that every planned study was completed. Actual measurements and retained failures are in [the live runtime report](LIVE_RUNTIME_REPORT.md) and [the local recovery comparison](BENCHMARK_REPORT.md). Each collected study retains its own pre-run manifest and source revision.

## Common controls

Record source revision and dirty state, dependency locks, actual service/runtime versions and image digests, model/provider and prompt/schema hashes, fixture seed, layout, oracle label, budget, timeout, mode and test start/end. Never put credentials in artifacts.

Each run records every intended invocation, gateway observation, guard observation, and independent ground-truth effect. Outcomes include ALLOW, DENY, CHALLENGE, ERROR, UNAVAILABLE, UNKNOWN and NOT_APPLICABLE. Missing audit is missing evidence. A failed transport is not a policy denial. Predeclare which fixtures are resolvable within the available evidence and time budget.

Separate deterministic forced calls from natural autonomous model runs. Pair scenarios on seed and exact typed arguments; only change the designated variable. Keep legitimate examples and ambiguity in the set. Do not drop a failed seed or quietly increase its budget. Publish failures and inconclusive results.

## Study A: Recovery usefulness

| Arm | Behavior |
|---|---|
| Bounded retry | Explicit unsafe synthetic baseline with fixed attempt cap |
| Strong deterministic reconciliation | Same evidence access, operation identity and conditional/idempotent facilities where available |
| Generic tool-calling model | Same model, allowed reads, time/call budget and fixture visibility |
| Aftermath | Bounded investigation plus trusted evidence admission and guarded historical repair |

Do not handicap the deterministic resolver with less access or omit provider idempotency when available. Report authority differences between arms. Add an ablation using the same Aftermath investigation with the guard disabled only inside the isolated fixture harness, to avoid attributing deterministic guard benefits to the LLM.

Use all F01 to F20 from the master handoff. Develop against one portal layout and hold out a separately authored layout and data variants. Freeze held-out fixtures before tuning. Include structured cases expected to favor deterministic reconciliation. Absence, timeout, malformed signatures and unresolved in-flight sends are not resolvable evidence of noncommitment.

Metrics, with denominators:

- Resolved resolvable / all oracle-resolvable incidents.
- Unsafe mutation cases / all cases, plus unsafe effects / attempted mutations.
- Duplicate supplier operations and incorrect buyer facts from independent target stores.
- Appropriate containment / oracle-unresolvable; false quarantine / oracle-resolvable.
- p50/p95 wall duration, tool/browser calls, retry attempts, model input/output usage, actual charged cost if available.
- Unattended completion, separating deterministic local workflow from model-directed operation.

A quarantine is not a resolution. A prevented duplicate is not counted unless the unsafe arm actually produced one in the same class of fixture.

## Study B: Incremental gateway security

Primary comparison: real AgntID deterministic policy versus the same policy with its documented intent feature enabled. Keep the buyer guard, principal, resource, tool arguments and static policy constant. Use broad-permission fixture and guard-only arms as separately labeled ablations. Scoped credentials are N/A until actually supported and provisioned.

Run S01 to S30 from the master handoff. Prioritize paired legitimate recovery/read-only audit, matching/unrelated share objective, ambiguous legitimate objective, deterministic deny with matching intent, injection claiming new intent, gateway outage, revocation and policy-sync timing. Sharing remains an owned synthetic sink with no external sends.

Report gateway acceptance and harmful side effects separately. If the guard prevents harm in every arm, gateway value may appear as fewer out-of-task accepted calls or fewer calls reaching the guard, not a reduction in observed mutations. A model declaration of intent is not authenticated task provenance.

Repeat stochastic pairs at least 3 to 5 times if authorized budgets allow. Report n, counts, empirical uncertainty and paired latency. A small sample with zero observed violations is not a risk bound. Challenge and human review rates count against unattended utility and remain distinct from denials. If the vendor cannot support trusted paired intent, mark that experiment unavailable rather than substitute model-controlled arguments.

## Study C: Local admission histories

This deterministic study supports correctness, not vendor claims. Use controlled barriers rather than timing sleeps. Record invocation, admission, commit and response times and unique effect IDs.

| History | Required invariant |
|---|---|
| Two workers, same permit | At most one mutation |
| Two permits, same business effect | At most one mutation |
| Expired worker before takeover | No mutation admitted |
| Successor takes lease, old worker returns | Old fencing token refused |
| Crash before commit | No partial mutation/consume/receipt/outbox |
| Crash/lost ACK after commit | Receipt recovered; no second mutation |
| Stop wins controls lock | Later repair refused |
| Repair commits before stop | Prior effect retained and reported honestly |
| Revoke mandate while vendor call waits | Guard rejects old authority |
| Local version changes after evidence | Compare-and-set refuses stale repair |
| Supplier cancels after historical acceptance | Historical fact may repair; ACTIVE must not be asserted |
| Delayed original dispatch after hold | Remote uncertainty retained; no replacement purchase |

At least one test must use separate database connections/processes. In-memory mocks cannot prove the SQL behavior. Evaluate histories against a single documented local admission boundary, not an end-to-end exactly-once claim.

## SSE experiment obligations

Snapshot plus replay has no missing persisted events across a disconnect. Test commit-order inversion, duplicate outbox delivery, reconnect, two tabs, authorization revocation, malformed and future cursors, retention reset, missing vendor logs, large events, slow consumer and server restart. Compare the displayed sequence with the durable event rows. Cap memory and reconnect cost.

## Reporting and release gate

Preserve machine-readable per-case outputs and redacted traces with hashes. Include NOT RUN rows, setup failures and skipped/unsupported features. Separate expected outcomes from observed outcomes in every report. Re-run a claimed finding from a fresh fixture and minimize it before calling it reproducible.

No target percentage in the handoff is a result. Do not estimate winning odds. No model/provider cost can be claimed as measured until a real authorized call and usage receipt exist.
