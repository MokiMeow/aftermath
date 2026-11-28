# Architecture

Version 0.3.0 extends the buyer-owned mandate with a read-only audit objective. It uses the existing durable mandate table and requires no schema migration. The objective is fixed when the trusted fixture orchestrator detects the incident. Re-detecting the same operation with a different objective is refused. Read-only mandates never admit a worker lease or a repair permit, even if an upstream component permits a recovery call.

The protected client also treats native enforcement evidence as a required protocol contract: it checks task and tool binding, unique stages, successful intent/policy and confirmed upstream execution. The trusted task compiler names the exact configured workflow or checkpoint tool and assigned incident. External notes do not participate in authority compilation. Authority and task text are deliberately separate from model-generated explanations.

Aftermath repairs the buyer's record of an existing supplier operation. It separates task authorization, business admission and independent effect verification.

## Services and authority

| Component | Owns |
| --- | --- |
| Operator console | Authenticated task submission, incident views, persisted reports and event streaming |
| Model planner, optional | A strict proposal for the assigned incident; no business credentials |
| AgntID runtime | Task preparation, intent and policy for the outer workflow invocation |
| MCP gateway | Two runtime-facing business tools: `recover_incident` and `get_recovery_checkpoint` |
| Recovery executor | Fixed investigation using buyer, supplier, warehouse and the owned supplier browser portal |
| Buyer | Purchase intent, mandate, retry hold, lease/fence, evidence admission, permit, stop epoch, repair and effect receipt |
| Supplier | Original operation and signed historical acceptance claims derived from its store |
| Warehouse | Corroborating reservation data, including its shared provenance |

Buyer, supplier and warehouse use separate stores and service credentials. An internal gateway credential performs recovery primitives; the credential exposed to AgntID cannot call claim or repair primitives directly.

## Recovery flow

1. Look up an existing effect receipt before retrying work.
2. Claim the assigned incident with a buyer-issued lease and increasing fence.
3. Hold future retries and read the original purchase intent.
4. Collect warehouse corroboration and inspect the fixed supplier portal with Playwright.
5. Compare typed browser fields with the signed supplier receipt, exact order and operation.
6. Issue a short-lived permit bound to the evidence digest and current buyer authority.
7. Apply the historical acknowledgment under the buyer guard.
8. Independently reread the buyer and record verification.

Conflicting, invalid or unavailable proof produces containment. A hold cannot retract an already dispatched original request. A lost local repair response triggers receipt lookup rather than a replacement purchase.

Historical acceptance and current fulfillment are stored separately. Evidence that a supplier accepted an order at an earlier time does not establish that the order is still active.

## Buyer commit boundary

SQLite `BEGIN IMMEDIATE` serializes admission and mutation. The repair checks current mandate, phase, policy revision, expiry, stop epoch, lease owner/fence, order version, retry hold, receipt binding and an unused permit. Permit consumption, acknowledgment repair, effect receipt and event are written in the same transaction. The business-effect key prevents two permits from recording the same repair.

Stop changes the authoritative buyer epoch through the same admission boundary. An earlier committed repair remains recorded; later repair admission sees the changed epoch. Browser, model and network operations occur outside the write transaction.

The executor has an eight-call investigation budget, two transient read retries, a 120-second run/mandate deadline, a 45-second lease and a permit lifetime of at most 30 seconds. Late worker output cannot renew authority. A successor obtains a new fence and reconciles any existing receipt.

## Task-aware execution

Version 0.5.0 makes task handles single-use. Closure revokes local dispatch immediately, then coordinates with preparation under a per-handle lifecycle lock. A close during catalog discovery prevents a late open. A close during an opening request waits for preparation to release the lock and reconciles the attempted native task. A positive native close acknowledgement is required; an unconfirmed close never restores local authority. Closing the parent also revokes unused child handles. This prevents new dispatch, while already dispatched remote work still requires the separate buyer stop/epoch boundary.

The connected model process inherits an explicit set of OS and authentication-location environment names. Unrelated database, cloud and service credentials are excluded. Each model job now keeps one trusted MCP verification connection, performs a fresh checkpoint after its action and again at completion, then closes the connection. State is never cached across those reads.

Protected startup requires an explicit AgntID profile. Trusted code compiles the assigned task and exact incident into the runtime contract. It opens a fresh task, discovers mapped tools, checks task preparation and shortlist, invokes through the runtime and closes the task. A refusal or transport failure produces no direct repair fallback. The trusted orchestrator can still hold retries and contain uncertainty.

The optional model selects a bounded action, not the internal investigation steps. Its typed objective is either recovery or read-only audit. Local admission refuses a write under read-only authority; a successful checkpoint plus trusted readback completes the audit. The controlled intent-pair experiment forces the unchanged invocation through AgntID, separately from that product filter.

The original per-tool integration encountered output projection that omitted required typed fields. The revised `recover_incident` workflow keeps permits, signatures and version checks inside trusted code. [Actual observations](LIVE_RUNTIME_REPORT.md).

## Scoped inspection and explicit recovery

Version 0.4.0 adds an optional delegation path. The trusted coordinator opens a read-only parent task and one AgntID delegation with the assigned incident and checkpoint action. The application handle permits one exact checkpoint call, refuses extra arguments and other incidents before transport, and revokes itself locally before requesting native closure. Native preparation must acknowledge matching task and delegation identifiers. The native action name and canonical policy identifier name the same action in separate namespaces.

The inspection task closes before a distinct recovery task opens. Only the coordinator's typed recovery objective can create that second task. A child result never supplies an objective, task ID, delegation ID or repair permission. Buyer-owned mandates remain the final write boundary. A read-only mandate cannot be upgraded even if a coordinator requests recovery.

Both contexts use the same configured workload principal. This is scoped delegation, not independently authenticated specialist identities. Native execution flows bind the root task but omit the delegation identifier. Reports therefore distinguish the acknowledged delegation and sent context from the returned task-bound flow. Protected preparation also requires the workflow tools to be visible before opening a task; HTTP readiness alone is insufficient.

## Event and report flow

The buyer allocates event sequence and commits its event under the same write transaction. Console snapshots and replay use the persisted sequence; reconnect resumes after the recorded cursor. Streams enforce operator authorization, bounded reads and explicit reset when history is unavailable.

The workbench keeps request, runtime decision, local guard outcome, effect receipt and verification distinct. If containment follows an unsuccessful worker, its report preserves the worker's original state and records the buyer's confirmed final state separately.

The public demo is an isolated browser-memory replay of captured synthetic runs. The downloaded local/protected runtime performs actual service, MCP and browser operations. [Walkthrough](DEMO.md), [security boundaries](SECURITY_AUDIT.md).

## Code map

| File | Responsibility |
| --- | --- |
| `aftermath/worker.py` | Bounded recovery and protected outer workflow |
| `aftermath/agntid_runtime.py` | Native MCP task contract and runtime observations |
| `aftermath/delegation.py` | One-read child scope, closure and separately authorized recovery |
| `aftermath/history_checks.py` | Independent reference model and real SQLite ordering exploration |
| `aftermath/model_planner.py` | Connected-client/BYOK proposal adapters and bounded model loop |
| `aftermath/gateway.py` | Scoped MCP ingress and business-tool dispatch |
| `aftermath/buyer.py`, `aftermath/store.py` | Authority, evidence, atomic admission and event ledger |
| `aftermath/console.py` | Operator API, saved reports and authenticated SSE |
