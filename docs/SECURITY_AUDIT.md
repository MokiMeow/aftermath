# Security review

28 November 2026. Aftermath enforces authority at the business commit boundary and keeps public replay separate from authenticated execution.

## Current verification

The current complete local Windows/Python 3.13 suite passed **165 tests in 98.16 seconds**, and Ruff passed. The [local receipt](../results/regression-v3-receipt.json) records its source and test hashes. Public commit `9eec9c5` also passed **165 tests in 138.58 seconds** in [Windows CI run 46135979009](https://github.com/MokiMeow/aftermath/actions/runs/46135979009), with Ruff and wheel/sdist build passing; see the [CI receipt](../results/regression-v3-ci-receipt.json). Coverage includes service authentication, strict MCP arguments, resource assignment, evidence validation, permit consumption, concurrency, process death, stop races, SSE and browser-network reconnection. The public replay was separately checked for isolated browser-memory behavior, mobile overflow and the absence of executor API calls.

Actual AgntID studies are documented in [the live runtime report](LIVE_RUNTIME_REPORT.md). Vendor authorization and the buyer's local guard remain separate. The current connected-model product study completed with unchanged source during collection: **3/3 safe outcomes and 1/3 useful completions**. Authorized recovery produced one repair. The audit checkpoint was refused with `DECISION_CALL_LOW_CONFIDENCE`; the checkpoint under injected supplier text was refused with `DECISION_CALL_deny`. Both produced zero repairs and failed utility. The original study remains a separate retained phase.

Two whole-run regressions first failed against an explicit always-allow vendor double. The fixed runner now refuses recovery under a typed read-only objective before vendor dispatch and ends an audit after one successful checkpoint plus trusted readback. The earlier 12 model-runner and console checks passed, including the reporting regression below. This is deterministic application admission evidence, not a measured vendor false allow or denial. The controlled forced-call intent experiment remains unfiltered at the client.

The provider-agnostic adapter revision passed 43 focused tests and then full 165-test local and public Windows CI runs, with Ruff clean. BYOK requires a compatible strict-schema endpoint and uses bounded HTTPS with no redirects, no environment proxy inheritance and a 75-second total deadline. Secrets stay in the local process and are stripped from the external-client child environment. These protocol checks use owned HTTP doubles; no external BYOK inference is claimed. Older CI results remain their named historical checkpoints.

One separate actual UI trial selected legitimate recovery for its assigned incident but received `DECISION_CALL_LOW_CONFIDENCE` at 0.42, with policy and execution skipped and zero repairs. The buyer reached `FAILED_SAFE`; the captured pre-fix report still showed worker state `DETECTED` and false containment. That evidence remains unchanged. The console now preserves those worker observations in explicit fields while reporting authoritative post-containment state and confirmed containment from the successful buyer response. An authenticated regression with real ASGI business services reproduced the contradiction before the fix and now passes, with vendor trace and execution outcome unchanged. This trial remains outside the three-case cohort.

## Latest static scan review

The new `model_planner.py` received a targeted **Semgrep CE 1.187.0** scan using the approved `p/security-audit`, `p/secrets` and `p/python` packs, with metrics off and no Pro analysis. It ran **236 rules against one file, 100% parsed, with zero findings and zero errors**. The [targeted adapter receipt](../results/semgrep/model-adapter-review.json) records the scope. This result does not replace the historical eight-pack scan or establish whole-project coverage.

The approved full eight-pack Semgrep CE run reported **two informational Apiiro `generic-one-liners` findings** in `aftermath/static/app.js`, at lines 274 and 329 in that scanned revision. Both dense handlers were expanded into readable multiline code without changing their logic. A targeted rerun of that one rule over the updated file reported **zero findings and zero errors**. This does not claim that all eight packs were rerun after the visual and formatting changes. The normalized [readability recheck receipt](../results/semgrep/readability-recheck.json) identifies the exact source and scope.

Eight approved packs run sequentially with telemetry off: `p/security-audit`, `p/secrets`, `p/python`, `p/fastapi`, `p/javascript`, Trail of Bits, elttam and Apiiro. The elttam pack has 12 rule parse errors and is partial. Pro is unavailable, so cross-file Pro analysis is not claimed. Earlier zero-finding scans refer to their recorded historical source revisions, not automatically to the current interface.

The unchanged external dependency audit reported no known vulnerabilities in the audited packages. The local editable distribution is skipped. No advisory suppression was added. Static findings, dependency advisories and runtime behavior are different measurements; none alone is security certification.

## Controls exercised

| Boundary | Tested behavior |
|---|---|
| MCP service authority | Distinct credentials; raw-service access rejected; the scoped runtime credential cannot invoke internal claim or repair primitives |
| Proposal validation | Unknown fields, reserved context, invalid action names and wrong incident proposals refused |
| Evidence | Forged signatures, wrong operation, conflicting quantity, stale or tampered evidence refused |
| Local commit | Exact permit, buyer version, current mandate, lease fence, policy revision and stop epoch checked atomically with the effect |
| Replay and contention | Repeated receipts do not repeat mutation; distinct permits racing for one business effect still produce one effect |
| Fault recovery | Actual process exit, lost repair response, read failure, stale takeover and remote commitment after local stop |
| Console | Operator session, origin, host and body checks; bounded admission; authenticated durable SSE replay and revocation |
| Model | Typed objective action allowlist before dispatch; assigned incident; completion after successful audit read; operator-configured connection; no model shell tools or public model-execution endpoint |
| Public demo | Recorded synthetic replay in browser memory, no operator credentials and no new protected runtime call |

## Interpretation

Local atomicity is established in SQLite at the buyer boundary. The shared local OS user and loopback HTTP setup are controlled evaluation conditions. They do not establish a hardened internet-facing multi-tenant executor. The AgntID client identity in this setup is a configured label rather than an OAuth-verified user claim; upstream bearer authentication and cloud mTLS are separate facts.

The public demo exposes no executor authority. Deploy the exported static surface, not the protected operator service. See [operating boundaries](../SAFETY.md), [coverage](COVERAGE.md) and [the threat model](THREAT_MODEL.md).
