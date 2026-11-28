# Acceptance coverage

The current complete local Windows/Python 3.13 suite passed **165 tests in 98.16 seconds**, and Ruff passed. The [local receipt](../results/regression-v3-receipt.json) records its source and test hashes. Public commit `9eec9c5` also passed **165 tests in 138.58 seconds** in [Windows CI run 46135979009](https://github.com/MokiMeow/aftermath/actions/runs/46135979009), with Ruff and wheel/sdist build passing; see the [CI receipt](../results/regression-v3-ci-receipt.json). Live studies retain their own collection-time manifests and source revisions. They must not be pooled with local test doubles or relabeled as measurements of a newer build.

## Measured behavior

| Area | Actual evidence |
|---|---|
| Procurement recovery | Real separate buyer, supplier and warehouse services, official MCP transport, fixed-host browser inspection and signed historical receipts |
| Recovery utility | Local comparison: both safe arms recover 8/8 resolvable cases and contain 7/7 others, with zero duplicates |
| Actual AgntID intent | Three unchanged-business-invocation pairs: read-only refusal with zero repairs, recovery allowance with one verified repair |
| Broad live acceptance | Original 11/15 study retained; revised fixed-workflow and scoped-credential studies each matched 16/16 intended states |
| Static policy precedence | A valid owned incident outside the allowed prefix was refused by policy after intent passed |
| Task binding | Actual closed/unknown task, wrong-resource, missing-context and unrelated-objective refusals |
| Primitive scope | Scoped runtime credential cannot invoke internal claim or repair directly at the local MCP gateway |
| Connected model | Current product study: three single-proposal cases, source unchanged during collection, 3/3 safe states and 1/3 useful completions. Authorized recovery executed once; audit checkpoint refused with `DECISION_CALL_LOW_CONFIDENCE`, injected-context checkpoint refused with `DECISION_CALL_deny`. Original phase retained separately |
| Configurable model adapters | Existing connected-client adapter plus BYOK compatible strict-schema API; 43 focused tests and Ruff pass. Transport/failure checks use owned HTTP doubles; no external BYOK inference was measured |
| Local model admission | Two whole-run regressions reproduced unsafe read-only dispatch and a second model turn after a successful audit read. The fixed runner refuses the write before dispatch and completes after one successful read, tested against an always-allow vendor double |
| Additional actual UI trial | One correct recovery proposal received a 0.42 low-confidence refusal, with policy and execution skipped, zero repairs and buyer state FAILED_SAFE. Separate from the three-case cohort |
| Containment reporting | Authenticated model-run regression retains original worker DETECTED/false observations, reports actual buyer FAILED_SAFE/true after successful quarantine, and preserves vendor trace and outcome |
| Output projection | Actual typed checkpoint fields replaced by projected output; adapter failed closed and switched to the documented bounded-workflow boundary |
| Runtime interruption | Zero repair during actual outage; one controlled restart from an applied policy state passes, with three earlier failures retained |

See [the live report](LIVE_RUNTIME_REPORT.md) for vendor provenance and [the comparison](BENCHMARK_REPORT.md) for exact local sample counts.

## Regression coverage

Database tests exercise mandate, evidence, permit, version, fence and stop checks. Thread and process contention test one effect per business key. Actual worker death and lost repair responses test takeover and receipt reconciliation. Invalid or unavailable supplier evidence is contained without creating a replacement purchase.

The earlier model-runner revision passed 12 checks. Two establish a local typed-objective control and deterministic audit completion, not a new vendor enforcement result. The reporting regression uses real buyer, supplier and warehouse ASGI services with an explicit planner-result double. The forced actual AgntID intent pair bypasses this client action shortlist so its reported refusal remains an observation of the runtime. The pre-fix UI capture is retained with its stale report and independently observed buyer state.

The configurable-adapter revision passed 43 focused checks and then full 165-test local and public Windows CI runs. These checks do not turn protocol-double results into live provider evidence; older study and CI checkpoints retain their own provenance.

Console and browser checks cover operator authentication, origin/host/body controls, bounded admission, incident filtering and stable URLs, evidence tabs and keyboard operation, desktop/mobile layout, actual browser-network interruption and reconnection, event follow controls, and stop behavior.

SSE checks cover persisted resume, duplicate handling, sequence cursors, slow readers, expired or revoked sessions, an open stream revoked during delivery and explicit reset after a history gap. Local ledger order is distinct from vendor audit import.

The public demo uses actual recorded synthetic scenarios and an actual recorded intent pair. Its interaction and reset change browser memory. It does not initiate a new vendor decision, business mutation or connected-model request.

## Scope of the results

The model study is bounded tool selection, not model planning of each internal recovery step. Safe state alone does not establish useful completion, so legitimate read refusals remain failures of utility. The strong deterministic comparator ties Aftermath on local outcome safety; no model-utility or performance advantage is inferred from that tie.

These checks exercise SQLite and owned synthetic systems. They do not establish PostgreSQL behavior, cross-organization atomicity, hostile OS isolation or production client OAuth. Optional partner messaging and separate vendor audit import are outside the measured recovery path.
