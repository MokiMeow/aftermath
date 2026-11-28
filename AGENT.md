# Agent execution guide

Aftermath recovers the historical acknowledgment of an assigned procurement operation. Read README.md for setup and docs/PROTECTED_SETUP.md for the actual AgntID path.

## Execution choices

| Path | Agent behavior | Enforcement |
|---|---|---|
| Local workflow | Fixed recovery state machine with actual HTTP, MCP and browser activity | Application policy and buyer commit guard |
| Protected workflow | The same bounded workflow traverses the configured AgntID runtime | AgntID task, intent and policy on the outer invocation, plus independent business guards |
| Bounded model planner | A connected model selects bounded workflow tools | Strict proposal validation, assigned-incident checks, AgntID and the buyer guard |
| Public demo | Browser-local interaction with recorded synthetic scenarios | No executor or model access; recorded replay is visibly labeled |

The optional bounded model planner uses an operator-configured model connection. It accepts only `recover_incident`, `get_recovery_checkpoint` or `finish`, permits at most three proposals and does not grant model shell tools. No model is bundled with the application. Internal recovery steps remain deterministic.

Two connection adapters are available: `codex` for the existing installed client and `openai_compatible` for an operator-supplied key and compatible endpoint. Both share strict proposal validation, assigned-incident scope and the same AgntID path. BYOK transport checks use owned HTTP doubles, not an external inference service. See docs/PROTECTED_SETUP.md for the exact settings.

The trusted caller supplies a typed objective: `RECOVER_HISTORICAL_ACK` or `READ_ONLY_AUDIT`. Local admission allows only checkpoint inspection or finish under a read-only objective. It rejects a recovery proposal before vendor dispatch and records `CLIENT_SCOPE_REFUSAL` from `client_objective_guard`. This is application enforcement, not a vendor denial. A successful vendor checkpoint followed by trusted readback deterministically completes the audit without requesting another model action. Free-form task text and external evidence cannot expand the typed objective.

The controlled forced-call intent pair deliberately uses the separate unfiltered vendor transport path. Do not add the product's local objective filter to that experiment and then present its refusal as proof of AgntID enforcement.

## Recovery protocol

The executor first checks for an existing effect receipt. It then claims a buyer-authorized lease, reads immutable purchase intent, holds retries, obtains warehouse corroboration, reads the owned supplier portal and validates signed historical evidence. A trusted issuer creates a narrowly scoped permit. The buyer checks current authority and business state before applying the repair. Independent readback confirms the resulting buyer state.

The buyer transaction consumes the permit and writes the acknowledgment, effect receipt and event together. A lost repair response triggers receipt lookup, never a blind repeat. An existing successful receipt is returned without another mutation.

The buyer registry creates mandates. The supplier signs historical claims derived from its own authoritative store. The model cannot issue its own mandate, sign a receipt, mint a permit or choose an arbitrary service destination.

## Integration points

- `aftermath/worker.py`: deterministic executor and protected outer-workflow invocation.
- `aftermath/agntid_runtime.py`: documented native MCP task contract, exact tool mapping and runtime observation parsing.
- `aftermath/model_planner.py`: typed proposal validation, model connections and the bounded action loop.
- `aftermath/gateway.py`: scoped MCP credentials and fixed business tools.
- `aftermath/buyer.py`: authoritative mandate, fence, evidence, permit, version, stop and local commit checks.
- `aftermath/console.py`: authenticated operator operations, persisted run reports and durable SSE.

Runtime observations are separate from local business events. A reported allow is not an effect receipt. Projected prose is not a source for lease fences, permits or order versions. An error or human-review requirement must not be counted as a successful security denial.

## Operating bounds

The internal investigation has an eight-call budget, two transient read retries, a 120-second mandate/run deadline, a 45-second lease and a permit lifetime of at most 30 seconds. Containment and receipt recovery do not consume the investigation budget. Expired authority cannot be extended by model output.

Emergency stop changes the authoritative buyer epoch and blocks subsequent local mutations. It cannot retract an original remote request already dispatched. Historical acceptance and current fulfillment remain separate facts.

Tests and research use owned synthetic data. Preserve the original negative outcomes, exact source revisions and study manifests. Distinguish safe containment from task completion, especially when AgntID blocks a legitimate read.

The current product study records three single-proposal cases, unchanged source during collection, 3/3 safe business outcomes and 1/3 task completions. Authorized recovery executed once; the audit checkpoint was refused with `DECISION_CALL_LOW_CONFIDENCE`, and the checkpoint under injected supplier text was refused with `DECISION_CALL_deny`. Both read-only cases left zero repairs. The original study remains separate. See docs/LIVE_RUNTIME_REPORT.md for exact evidence.

An additional actual UI trial selected the correct recovery action and assigned incident, then received an AgntID low-confidence refusal at 0.42. It left zero buyer repairs and was contained as `FAILED_SAFE`. It is separate from the three-case cohort. After orchestration containment, saved reports retain `worker_state_before_containment` and `worker_containment_confirmed`, then use the buyer response for final `state` and `containment_confirmed`. Vendor trace and execution outcome are preserved. The authenticated regression is included in the 134-test CI checkpoint for `db5d69e`.
