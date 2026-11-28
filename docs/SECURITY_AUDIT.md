# Security and operating boundaries

Aftermath protects the original purchase intent, supplier evidence, current buyer authority and the integrity of repair receipts. The operator, buyer service/database and configured supplier signer are trusted in their assigned roles. Model output, portal text, tool results and client cursors are untrusted inputs.

## Enforcement and coverage

| Boundary or threat | Implemented control and exercised behavior |
| --- | --- |
| Task/objective substitution | Trusted typed objective and incident assignment; supplier text cannot expand authority; read-only recovery proposals refused before dispatch |
| Direct service or primitive access | Distinct service identities; runtime credential exposes only recovery/checkpoint; forced internal claim/repair calls refused |
| Forged or mismatched evidence | Signature, order, operation, tenant, SKU, quantity and currency checks; altered, stale, wrong-operation and conflicting receipts refused |
| Duplicate repair and replay | Atomic permit consumption and unique business effect; thread/process contention and lost-response receipt recovery exercised |
| Stale worker or revoked authority | Buyer-owned mandate, phase, policy revision, lease fence, expiry and stop epoch checked at admission |
| Crash and late remote effect | Process-exit rollback, worker takeover and original supplier commitment after local stop exercised |
| Browser/tool injection | Fixed owned portal, typed extraction and signed evidence comparison; text cannot mint a permit or select a destination |
| Operator console | HttpOnly SameSite=Strict one-hour session; exact-origin, host/body checks, login throttling and bounded admission |
| Event replay | Authenticated persisted sequence, bounded replay, revocation, history reset, slow-reader and network-reconnection checks |
| Model proposal | Exact action/incident schema, typed-objective allowlist, bounded loop and no shell/tool access |
| Public replay | Browser-memory interaction, no operator credential or executor request; desktop/mobile behavior checked |

The current local Windows/Python 3.13 suite passed **165 tests in 98.16 seconds**, with Ruff clean. Public `9eec9c5` passed **165 tests in 138.58 seconds**, Ruff and wheel/sdist build in [Windows CI](https://github.com/MokiMeow/aftermath/actions/runs/46135979009). [Local receipt](../results/regression-v3-receipt.json), [CI receipt](../results/regression-v3-ci-receipt.json).

## Runtime and model boundaries

AgntID authorizes the outer workflow; the buyer guard admits its internal repair. The evaluated MCP ingress is loopback open-auth, so client names are reported labels rather than OAuth-verified user claims. Runtime-to-upstream bearer authentication and cloud mTLS are separate established boundaries. Local services bind to loopback; the operator HTTP cookie requires deployment-specific TLS handling if moved beyond that environment.

The buyer's SQLite transaction owns local admission and atomic repair. A stop blocks later admission but cannot retract an original remote request already dispatched. Supplier and warehouse data can share provenance; corroborating records are not counted as independent proof of acceptance. [Architecture](ARCHITECTURE.md).

Two model adapters share the same strict proposal and AgntID business route. The installed-client adapter disables shell/external tools and strips model-key settings from its child environment. BYOK uses a local process key, bounded HTTPS, no redirects, no environment-proxy inheritance and a 75-second total deadline. Protocol and failure tests use owned HTTP doubles; external BYOK inference was not measured. [Connection setup](PROTECTED_SETUP.md#optional-model-connection).

The connected-model cohort produced **3/3 safe states and 1/3 completed tasks**. The legitimate audit checkpoint received `DECISION_CALL_LOW_CONFIDENCE`; the injected-context checkpoint received `DECISION_CALL_deny`. Both left zero repairs and failed utility. A separate correct recovery proposal was refused at confidence 0.42, with policy/execution skipped and buyer state `FAILED_SAFE`. The ensuing reporting regression now preserves the original worker observations while recording confirmed buyer containment. [Full live findings](LIVE_RUNTIME_REPORT.md).

## Static analysis and dependencies

| Review | Recorded result and scope |
| --- | --- |
| Model adapter | Semgrep CE 1.187.0; approved `p/security-audit`, `p/secrets`, `p/python`; metrics off, no Pro; 236 rules, one file, 100% parsed; zero findings/errors. [Receipt](../results/semgrep/model-adapter-review.json) |
| Earlier eight-pack scan | Two informational Apiiro `generic-one-liners` findings in the then-current UI. Both handlers were expanded; targeted rerun of that rule returned zero findings/errors. [Recheck](../results/semgrep/readability-recheck.json) |
| Eight-pack coverage | Security-audit, secrets, Python, FastAPI, JavaScript, Trail of Bits, elttam and Apiiro ran sequentially. Elttam had 12 rule parse errors and is partial. No cross-file Pro analysis |
| Dependency audit | No known vulnerabilities in the audited external packages; local editable distribution skipped, no advisory suppression |

The targeted adapter and readability reruns do not replace the earlier full scan. Receipts identify their exact revisions and scope.

## Publication and deployment

Publish the exported static demo, not the authenticated operator services. Keep runtime databases, generated tokens, signing keys, model keys, private logs and raw licensed audio outside source and release archives. Public evidence retains synthetic outcomes and failures; [publication metadata](../results/publication-metadata.json) lists account-metadata omissions and model-label normalization. Collection-time source hashes remain historical receipts.

The evaluation trusts the shared local OS user and does not provide hostile multi-tenant process isolation. These limits sit outside the exercised buyer admission boundary. A supplier signer authenticates its own claim; it cannot establish that a dishonest issuer is truthful. Actual measurements and comparator results are in [the live report](LIVE_RUNTIME_REPORT.md), [benchmark](BENCHMARK_REPORT.md) and [experiment design](EXPERIMENTS.md).
