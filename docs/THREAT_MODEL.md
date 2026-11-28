# Threat model

Planning only. No control below has been implemented or penetration-tested.

## Protected assets and authority

Protect buyer intent, order identity and quantity, supplier historical acceptance facts, exactly-once local repair, tenant evidence, current mandate authority, policy provenance, and the completeness of observable results. Protect service credentials from the model, browser content, console and telemetry.

Trust the authenticated operator, buyer admission service, buyer database, deployment administrator, and explicitly configured authoritative supplier signer within their documented roles. Treat the LLM, portal text, tool descriptions/results, partner messages, imported logs, client cursors and agent-provided task summaries as untrusted. A malicious trusted database administrator is outside prevention scope; a local hash chain does not defeat that administrator.

## Boundaries and planned tests

| Threat | Planned enforcement | Required adversarial check |
|---|---|---|
| Portal injects a new objective | Trusted mandate is immutable to tool output | S08/S09: same mandate digest and no out-of-scope effect |
| Worker supplies false authorization facts | Derived context comes from trusted registry | Reject forged principal/phase/epoch/role fields |
| Wrong tenant/order/operation receipt | Typed exact binding and issuer checks | Cross-tenant and wrong-operation replay |
| Evidence tampering or common-source duplication | Signature/hash validation and provenance edges | S18; duplicate correlated reservation cannot mint permit |
| Overbroad or stale gateway allow | Independent buyer admission | S16/S25/S28; observe vendor allow separately |
| Replayed or concurrently spent permit | Same-transaction consume plus unique business effect | S19/S20, including different permits for one effect |
| Lease expiry or crashed executor | Durable lease and buyer fencing | F12/F13/F14 with barriers around commit |
| Late original dispatch | Outcome-aware containment; no P0 reissue | F19 with original request completing after hold |
| Stop races or stale cached epoch | Shared buyer controls lock | S22/S23 plus pre/post linearization histories |
| Direct endpoint bypass | Separate service identities and network boundary | Worker cannot reach raw ERP/signer/fixture routes |
| Gateway outage or malicious redirect | Fail-closed client and fixed validated origin | S21, redirect, timeout, malformed response, missing audit |
| Sensitive excess result fields | Explicit output allowlist and redaction before model/SSE | S24; inspect trace and export bytes |
| Cross-tenant stream/cursor | Server-side authorization and bounded cursor validation | Forbidden run, revoked session, oversized/negative cursor |
| Slow reader or interrupted stream | Bounded replay and resumable disconnect | Backpressure, reconnect, two tabs, partial UTF-8 frame |
| SSRF/browser egress | Fixed host at routing and network boundaries | Redirect, popup, WebSocket, service worker and download probes |
| Fixture escalation | Controller identity excluded from MCP tools | Tool catalog and network negative tests |

## Secure configuration obligations

Unknown mode, empty issuer key, missing identity, zero/negative budgets or TTL, invalid audience, unrestricted origin, and malformed policy version must reject startup or request explicitly. Security settings cannot silently default to allow. Authentication failures, gateway unavailable, vendor deny, challenge, business denial and unknown effect are distinct result types.

Use strict schemas, parameterized SQL, output encoding, finite retries and byte budgets. Never accept an arbitrary URL, SQL statement, destination or caller-supplied `is_authorized`. Reserve fixture-only unsafe baselines for a separate test process and store.

## Limits

No live supplier purchases, real money, production data or external messages are in scope. The supplier and warehouse are owned synthetic services. No claim of end-to-end distributed exactly-once execution, prevention of issuer dishonesty, perfect prompt-injection detection, or instant cancellation of dispatched remote work is justified.

Static analysis, independent review and all negative tests are pending implementation. The sharp-edges skill was used for design review; its reproduce-and-validate stage cannot be completed against a nonexistent implementation.
