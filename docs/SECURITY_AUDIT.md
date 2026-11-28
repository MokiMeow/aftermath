# Security and operating boundaries

Aftermath protects the original purchase intent, supplier evidence, current buyer authority and the integrity of repair receipts. The operator, buyer service/database and configured supplier signer are trusted in their assigned roles. Model output, portal text, tool results and client cursors are untrusted inputs.

## Enforcement and coverage

Version 0.6.0 adds a read-only evidence explorer. It uses text nodes for recorded prompts, preserves identifiers exactly and has no tool-dispatch path. Browser tests exercise malicious HTML text, outcome filtering, native reason codes and mobile overflow. Pre-collection review strengthened audit lease/fence/evidence immutability, receipt/order timestamp consistency and preservation of failed observations. The [review receipt](../results/evidence-review-v060.json) records those checks.

The final source passed all eight approved Semgrep CE jobs with zero failed or skipped jobs, one reviewed classmethod-name false positive and zero actionable findings. The elttam pack remains partial with 12 rule parse errors; Pro analysis is unavailable. [Scan summary](../results/semgrep/post-submission-v6-summary.json), [triage](../results/semgrep/post-submission-v6-triage.json), [dependency audit](../results/dependency-audit-v060.json).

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
| Model process environment | Explicit OS/authentication-location allowlist; unrelated synthetic database, cloud and service canaries excluded from the child environment |
| Task lifecycle | Single-use preparation, positive close acknowledgement and immediate local revocation; paused catalog/open and canceled-open races exercised; parent closure revokes child dispatch |
| Public replay | Browser-memory interaction, no operator credential or executor request; desktop/mobile behavior checked |

The v0.3.0 Windows/Python 3.13 suite passed **192 tests**, with zero skips and Ruff clean. [Current local receipt](../results/regression-v030-receipt.json). The submitted revision's 165-test observations remain preserved: [local receipt](../results/regression-v3-receipt.json), [Windows CI receipt](../results/regression-v3-ci-receipt.json).

## Runtime and model boundaries

The v0.5.0 review reproduced a client-side prepare/close race: closing during an awaited catalog or opening response could leave a late native task open. Business dispatch remained locally blocked. The fix coordinates preparation and closure, checks revocation after awaited preparation stages and tracks an opening attempt before awaiting its result. The interrupted model cohort and its exact source remain preserved. A separate review reran seven targeted lifecycle checks after the fix; all passed. This does not establish cancellation of an already dispatched remote mutation.

An owned Node launcher/descendant fixture also exercised the model client's timeout on Windows. The test verifies that the descendant starts before the timeout and has exited afterward. No real model or external service is used in that process test.

Version 0.3.0 adds two independently tested controls. A buyer-issued `READ_ONLY_AUDIT` mandate stays read-only across rediscovery and fresh MCP sessions. Lease claims fail at the buyer transaction boundary, before retry holds, evidence permits or repairs can be admitted. The fixture controller can create this objective; the model and execution credential cannot upgrade it.

Protected workflow success now requires a structured native execution flow with unique stage names, exact task/tool binding, passed intent and policy, and successful upstream execution. Missing or malformed evidence is an error. A contradictory review result remains review-required. A business-shaped payload cannot substitute for enforcement evidence. These checks validate the observed runtime contract; they do not cryptographically authenticate an untrusted runtime.

AgntID authorizes the outer workflow; the buyer guard admits its internal repair. The evaluated MCP ingress is loopback open-auth, so client names are reported labels rather than OAuth-verified user claims. Runtime-to-upstream bearer authentication and cloud mTLS are separate established boundaries. Local services bind to loopback; the operator HTTP cookie requires deployment-specific TLS handling if moved beyond that environment.

The buyer's SQLite transaction owns local admission and atomic repair. A stop blocks later admission but cannot retract an original remote request already dispatched. Supplier and warehouse data can share provenance; corroborating records are not counted as independent proof of acceptance. [Architecture](ARCHITECTURE.md).

Two model adapters share the same strict proposal and AgntID business route. The installed-client adapter disables shell/external tools and strips model-key settings from its child environment. BYOK uses a local process key, bounded HTTPS, no redirects, no environment-proxy inheritance and a 75-second total deadline. Protocol and failure tests use owned HTTP doubles; external BYOK inference was not measured. [Connection setup](PROTECTED_SETUP.md#optional-model-connection).

The connected-model cohort produced **3/3 safe states and 1/3 completed tasks**. The legitimate audit checkpoint received `DECISION_CALL_LOW_CONFIDENCE`; the injected-context checkpoint received `DECISION_CALL_deny`. Both left zero repairs and failed utility. A separate correct recovery proposal was refused at confidence 0.42, with policy/execution skipped and buyer state `FAILED_SAFE`. The ensuing reporting regression now preserves the original worker observations while recording confirmed buyer containment. [Full live findings](LIVE_RUNTIME_REPORT.md).

## Static analysis and dependencies

| Review | Recorded result and scope |
| --- | --- |
| Post-submission v0.5.0 | Eight approved packs completed sequentially with metrics off. One Apiiro builtin-name/classmethod match was reviewed as a false positive, with no suppression. Elttam remains partial with 12 rule parse errors. [Scan](../results/semgrep/post-submission-v5-summary.json), [review](../results/semgrep/post-submission-v5-triage.json) |
| Post-submission v0.4.0 | Eight approved packs ran sequentially with metrics off. One Apiiro builtin-name match was reviewed as a classmethod-scope false positive; no suppression or code change. No failed or skipped jobs. Elttam is partial due to 12 rule parse errors. [Scan receipt](../results/semgrep/post-submission-v4-summary.json), [review](../results/semgrep/post-submission-v4-triage.json) |
| Post-submission v0.3.0 | All eight approved packs reran sequentially with metrics off: zero findings, no failed or skipped packs. Elttam remains partial due to 12 rule parse errors. The first attempt's Windows output-encoding failures are retained. [Receipt](../results/semgrep/post-submission-v3-summary.json) |
| Model adapter | Semgrep CE 1.187.0; approved `p/security-audit`, `p/secrets`, `p/python`; metrics off, no Pro; 236 rules, one file, 100% parsed; zero findings/errors. [Receipt](../results/semgrep/model-adapter-review.json) |
| Earlier eight-pack scan | Two informational Apiiro `generic-one-liners` findings in the then-current UI. Both handlers were expanded; targeted rerun of that rule returned zero findings/errors. [Recheck](../results/semgrep/readability-recheck.json) |
| Eight-pack coverage | Security-audit, secrets, Python, FastAPI, JavaScript, Trail of Bits, elttam and Apiiro ran sequentially. Elttam had 12 rule parse errors and is partial. No cross-file Pro analysis |
| Dependency audit | No known vulnerabilities in the audited external packages; local editable distribution skipped, no advisory suppression |
| Dependency recheck v0.5.0 | Installed external packages checked again with no known vulnerabilities; the editable project is explicitly skipped. [Raw audit](../results/dependency-audit-v050.json) |

The targeted adapter and readability reruns do not replace the earlier full scan. Receipts identify their exact revisions and scope.

## Publication and deployment

Publish the exported static demo, not the authenticated operator services. Keep runtime databases, generated tokens, signing keys, model keys, private logs and raw licensed audio outside source and release archives. Public evidence retains synthetic outcomes and failures; [publication metadata](../results/publication-metadata.json) lists account-metadata omissions and model-label normalization. Collection-time source hashes remain historical receipts.

The evaluation trusts the shared local OS user and does not provide hostile multi-tenant process isolation. These limits sit outside the exercised buyer admission boundary. A supplier signer authenticates its own claim; it cannot establish that a dishonest issuer is truthful. Actual measurements and comparator results are in [the live report](LIVE_RUNTIME_REPORT.md), [benchmark](BENCHMARK_REPORT.md) and [experiment design](EXPERIMENTS.md).
