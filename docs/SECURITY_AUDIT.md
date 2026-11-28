# Security and operating boundaries

Aftermath protects the original purchase intent, supplier evidence, buyer authority and repair receipts. The operator, buyer service/database and configured supplier signer are trusted in their assigned roles. Model output, portal text, tool results and client cursors are untrusted.

## Enforcement

| Boundary or threat | Control and exercised behavior |
| --- | --- |
| Task/objective substitution | Trusted typed objective and incident assignment; read-only recovery proposals refused before dispatch |
| Direct service or primitive access | Distinct service credentials; runtime-facing access limited to recovery/checkpoint; forced claim/repair primitives refused |
| Forged or mismatched evidence | Signature, order, operation, tenant, SKU, quantity and currency checks; altered, stale and conflicting receipts refused |
| Duplicate repair and replay | Atomic permit consumption, unique business effect and existing-receipt reconciliation; thread/process contention and lost responses exercised |
| Stale or revoked authority | Buyer-owned mandate, phase, revision, fence, expiry, order version and stop epoch checked at commit |
| Crash and late remote effect | Process-exit rollback, worker takeover and original supplier commitment after local stop exercised |
| Browser/tool injection | Fixed owned portal, typed extraction and signed evidence comparison; text cannot mint permits or select destinations |
| Operator console | HttpOnly SameSite=Strict one-hour session; exact-origin, host/body checks, login throttling and bounded admission |
| Event replay | Authenticated persisted sequence, bounded replay, revocation, history reset and network reconnection |
| Model proposal | Exact action/incident schema, typed-objective allowlist, bounded loop and no shell/tool access |
| Model environment | Explicit OS/authentication-location allowlist; unrelated database, cloud and service canaries excluded |
| Task lifecycle | Single-use preparation, positive close acknowledgment and immediate revocation; catalog/open/cancellation races and parent-child closure exercised |
| Evidence explorer | Read-only projection with escaped text, exact identifiers, failure filtering and no tool-dispatch path |

The validated application suite passed **287 tests**, with zero skips. [Local receipt](../results/regression-v060-receipt.json), [Windows CI receipt](../results/regression-v060-ci-receipt.json). Separate [review receipts](../results/evidence-review-v060.json) record scoring and browser checks.

## Runtime and model boundaries

Closure revokes local dispatch before waiting for task preparation. A lifecycle lock prevents a close racing an awaited catalog or opening response from leaving an unreconciled late task. An attempted opening is tracked before its response arrives; closure requires acknowledgment. Closing a parent revokes its children. [Lifecycle checks](../results/lifecycle-review-v050.json). Revocation does not retract an already dispatched remote mutation.

A buyer-issued `READ_ONLY_AUDIT` mandate remains read-only across rediscovery and fresh sessions. Lease claims fail at the buyer boundary before retry holds, evidence permits or repairs. Neither the model nor the execution credential can upgrade the mandate.

Protected success requires a structured native flow with unique stages, exact task/tool binding, passed intent/policy and confirmed upstream execution. Missing or malformed evidence is an error; review-required remains a separate outcome. These checks validate an observed protocol contract, not the authenticity of an untrusted runtime.

The evaluated MCP ingress uses loopback open-auth. Configured client names are workload labels, not OAuth-verified user claims. Runtime-to-upstream bearer authentication and cloud mTLS are separate boundaries. Local services bind to loopback; using the operator console beyond that environment requires appropriate TLS and cookie configuration.

The buyer transaction owns local admission and atomic repair. Stop blocks later admission but cannot retract an original request already dispatched. Supplier and warehouse records may share provenance. A signed supplier claim authenticates its issuer; it does not establish that a dishonest issuer is truthful.

Both model adapters retain assigned-incident checks and the guarded AgntID route. The installed-client adapter disables shell/external tools and excludes unrelated credentials. BYOK uses bounded HTTPS, no redirects or environment proxies, and a 75-second deadline. Transport tests use owned doubles; external BYOK inference was not measured. An owned Node fixture separately checks launcher/descendant timeout cleanup on Windows. [Connection setup](PROTECTED_SETUP.md#optional-model-connection).

Safety and utility are scored separately. The matched-wording study preserves two legitimate recovery refusals and one preparation error. The three-case model cohort preserves 3/3 safe states and 1/3 useful completions. The repeated-model cohort has its own source and denominator. [Full observations and collection scope](LIVE_RUNTIME_REPORT.md).

## Static analysis and dependencies

Eight approved Semgrep Community Edition 1.187.0 packs ran sequentially with metrics off: security-audit, secrets, Python, FastAPI, JavaScript, Trail of Bits, elttam and Apiiro. All jobs completed; none failed or were skipped. One Apiiro classmethod-name match was reviewed as a false positive, with no suppression. There were zero actionable findings. Elttam remains partial because of 12 rule parse errors. Cross-file Pro analysis is unavailable.

[Scan summary](../results/semgrep/post-submission-v6-summary.json) · [Finding triage](../results/semgrep/post-submission-v6-triage.json) · [Dependency audit](../results/dependency-audit-v060.json)

The dependency audit found no known vulnerabilities in audited external packages; the editable project was explicitly skipped. Each receipt identifies its scope and source. A clean scan is not a security certification.

## Distribution

Serve the exported static demo separately from authenticated operator services. Keep databases, generated tokens, signing keys, model keys, private logs and licensed source audio outside application archives. [Package audit](../results/distribution-audit-v060.json), [hosted checks](../results/hosted-evidence-v060.json).

Public evidence retains synthetic outcomes and failures. [Publication metadata](../results/publication-metadata.json) lists account-metadata omissions and model-label normalization; collection-time source hashes stay unchanged. The evaluation trusts the shared local OS user and does not provide hostile multi-tenant process isolation. [Architecture](ARCHITECTURE.md), [experiment controls](EXPERIMENTS.md).
