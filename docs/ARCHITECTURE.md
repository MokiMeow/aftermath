# Architecture decision log

Proposed on 25 November 2026. All decisions below are design, not implemented guarantees. The master handoff remains the acceptance specification.

## D01: Separate historical acceptance from current fulfillment

Store an immutable supplier acceptance fact with operation ID, authoritative receipt identity and event time. Keep current fulfillment status separate. Recovering a lost acknowledgment must not mark a subsequently canceled order ACTIVE. Preserve the buyer's immutable intent snapshot, not a quantity copied from portal text.

For current-state mutation, require a cooperating provider's conditional operation/fence that actually protects the relevant state. A supplier GET followed by an ERP write is not distributed atomicity. Without cooperation, quarantine that objective. Historical acceptance repair remains possible after cancellation when its historical evidence is valid.

## D02: Put authoritative admission state at the ERP commit boundary

The worker proposes; the buyer admits. Buyer database owns mandates, their current phase/revocation, permits, controls/epochs, worker lease fencing, retry holds, effect ledger and transactional outbox. A separate worker database may hold convenience checkpoints, but cannot be authoritative for mutation admission.

Reason: consuming a permit in the worker store and changing the ERP in another store leaves a crash gap. Copying a stop epoch or mandate into the ERP without a synchronization protocol also leaves a revocation gap. The proposed co-location removes these local gaps without claiming cross-organization atomicity.

Supplier and warehouse retain separate stores and service credentials. Supplier signer derives claims from its authoritative operation store; no endpoint signs an arbitrary model-supplied claim. The agent cannot access the signer, issuer, fixture controller, databases, or internal service credentials directly.

## D03: Define the local linearization boundary

For a repair transaction, take locks in one documented order: tenant controls, mandate, lease/run, order, permit, effect ledger. Check the durable current authority while holding these locks. Validate exact tenant/principal/resource/operation/action, objective and phase, policy revision, deadline, epoch, live lease/fencing token, retry hold, evidence binding, expected buyer version and unused permit.

Apply the internal acknowledgment fact, consume the permit, write the receipt and effect key, and append the outbox entry in the same transaction. A uniqueness constraint on the business effect key prevents two different permits from producing the same repair. One transaction rollback must roll back all four effects. Do not hold database locks during network calls, browser work or model inference.

Stop takes the same controls lock and atomically changes stopped state and epoch. A repair linearized before stop can complete; one admitted after stop must fail. Repeated stop requests must be idempotent. No stop claim extends to already dispatched remote work.

Expiry uses trusted database time at admission. Bound transaction duration and document admission-time expiry semantics. A token that expires after the admission check does not retroactively undo a committed transaction. Test clock/deadline boundaries explicitly.

## D04: Make retries outcome-aware

The retry scheduler and hold installer must synchronize on the same operation record in the buyer store. If a send was already dispatched, a later hold cannot retract it. Record this uncertainty.

An absent supplier record is not proof of noncommitment. A delayed original request can still commit later. Reissue is P1 and requires durable deduplication for the same operation or a provider guarantee that excludes late commitment. The P0 agent never creates a replacement order.

After a lost local repair response, query the effect receipt. An already-consumed permit may return its existing receipt through a separate read-only path, but cannot authorize another mutation. A closed mandate must not block authorized read-only receipt recovery.

## D05: Fence stale workers at the buyer

Atomic lease claims issue monotonically increasing fencing tokens. The guard checks both token ownership and unexpired lease using current buyer state. A stale worker must fail even before a successor starts. An EXECUTING checkpoint is reconciled against the effect ledger after takeover; it is never treated as permission to repeat.

Browser and model timeouts consume budgets but cannot renew authority. Late results from an old epoch or lease cannot issue or consume a new permit. The same applies to queued gateway approvals and vendor policy sync delays.

## D06: Treat evidence as typed claims

Bind receipt signature, issuer/audience, exact operation, order, tenant, intended SKU/quantity/currency, authoritative event time, claim type, version, expiry and provenance. Use an audited signature library and pin one algorithm per issuer. Unknown issuer, algorithm, field or claim class fails closed. Canonical bytes and parsing rules need explicit tests.

Raw browser text is untrusted evidence, not authority. Browser extraction produces a candidate normalized claim, which a trusted verifier compares with the authoritative receipt. Warehouse reservations derived from the supplier event are correlated corroboration, not a second independent proof. Conflicting authoritative evidence quarantines the incident.

Initially use opaque server-side permits. Only introduce signed portable permits if a concrete service boundary requires them. A permit reference is not a bearer bypass: authenticated executor and current server-side checks remain mandatory.

## D07: Keep gateway and local enforcement distinct

Default protected startup rejects missing/incompatible runtime configuration. Local research uses an explicit separate startup profile and label. No runtime switch from protected to local/off is exposed to the agent or console. Policy inputs derived by trusted code cannot be replaced by optional model arguments. Allowed arguments must be the arguments actually executed, with strict typed canonical comparison where a callback is used.

Live integration status requires an observed authenticated call, authentic vendor decision evidence if available, and downstream state verification. Transport errors, challenges and missing audit remain separate outcomes. No local code may emit a vendor decision ID supplied by the model.

## D08: Make SSE resume consistent with commit order

Use persisted per-run event sequence allocated under a run-row lock within the same event transaction. A bare database sequence is insufficient: sequence allocation order can differ from commit order, allowing a high cursor to skip a late commit with a lower ID.

Read snapshot and high-water cursor from one consistent database snapshot; then replay strictly after that cursor. Treat notifications as wakeups only; the ledger is the source of truth. Outbox imports retain original source sequence but receive a local durable delivery sequence. Idempotent import keys prevent duplicates.

SSE uses same-origin authenticated access or fetch streaming with authorization headers. Never include bearer credentials or permits in URLs/events. Revalidate access periodically and on revocation, page by bounded batches, cap event bytes, heartbeat while idle, and disconnect slow readers with a resumable cursor. Missing retained history produces an explicit reset/snapshot response, not silent loss.

## D09: Minimize machinery and laptop load

Keep the proposed Python/FastAPI/official MCP SDK, PostgreSQL, and a lightweight console unless the actual runtime requires another stack. A simple React/Vite console is a viable reduction from Next.js because server rendering adds little to a local operations workbench. Choose after runtime access and eligibility, not by generating two implementations.

No Kafka, Redis, vector database, Kubernetes cluster, or cloud deployment unless access makes it necessary. Do not start Docker/WSL for this project under the laptop's current ZKAuth-only Docker rule. Request a specific exception only if essential; otherwise assess a project-local PostgreSQL process after distribution/license review. SQLite can support local experiments but cannot certify PostgreSQL concurrency behavior.

Use an isolated headless browser restricted to the owned portal at the process/network boundary as well as request routing. Block downloads, popups, service workers and redirects outside the allowlist. Request routing alone is not proof of network isolation.

The UI uses a neutral base and green accent; unknown states use neutral styling plus explicit text. Source labels must carry meaning without relying on color. No gold/amber, purple/violet, or emoji icons, consistent with the laptop UI rule.

## Assumption register

| Assumption challenged | Revised position | Proof still required |
|---|---|---|
| Three evidence sources provide independence | Trace shared provenance; source count is not independence | Correlated and conflicting evidence tests |
| Signed receipt proves business truth | Authenticates an issuer; a faulty issuer can still be wrong | Issuer trust model and negative fixtures |
| Short permit TTL solves races | Current locked state and fencing solve local admission | Concurrent replay and stop histories |
| SSE ID implies safe replay | Commit-consistent ordering and snapshot cursor are required | Inverted commit-order test |
| Worker cancellation stops effects | Cancellation is best effort outside buyer boundary | In-flight outcome reconciliation |
| Runtime allow means action succeeded | Gateway, guard and effect are separate observations | Correlated real traces |
| More LLM reasoning improves recovery | Only retain measured benefit over strong deterministic resolver | Held-out layout comparison |
| Latest MCP SDK will interoperate | Vendor-supported revision determines the pin | Real handshake and tool tests |

These are proposed fixes and test obligations, not discovered exploitable product vulnerabilities.
