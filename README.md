# Aftermath

Recover a missing purchase acknowledgment without placing another order.

A supplier accepts an order, but its acknowledgment never reaches the buyer. Aftermath holds retries, investigates the original operation, validates signed evidence and repairs the buyer's historical record. AgntID checks whether recovery fits the trusted task. A separate buyer guard admits the exact repair, then independent readback verifies its effect.

[Watch the 2K film](https://drive.google.com/file/d/1c_O64pS1t771Wono-cMZM80wcEPAS3fV/view) · [Try the interactive demo](https://aftermath-recovery-demo.vercel.app) · [Install from GitHub](#run-locally) · [Release downloads](https://github.com/MokiMeow/aftermath/releases/tag/v0.6.0)

![Aftermath recovery workbench](docs/screenshots/overview.png)

The workbench connects the incident, trusted objective, proposed action, authorization decision, effect receipt and independent verification. Search by incident, order or operation; inspect evidence; compare intent; and follow persisted events. The hosted UI replays actual captured synthetic runs. The downloaded runtime executes new work against owned services.

## Current development

Version 0.6.0 adds a matched native-wording study and an evidence explorer. Open Experiments to inspect the recorded task, native decision, independent before-and-after state and exact repair receipt. Filter unsuccessful trials and open their raw observations. The earlier task-handle revocation, scoped delegation, model environment isolation and buyer commit guards remain enforced. The submitted [v0.2.1 release](https://github.com/MokiMeow/aftermath/releases/tag/v0.2.1), film and original observations remain preserved. These additions are post-submission development.

## Same action, different authority

The submitted revision's three actual AgntID experiments held the principal, recovery tool, incident arguments and static policy fixed. A read-only audit objective was denied with zero buyer actions. A recovery objective was allowed with one independently verified repair per incident. The post-submission cohort adds two separately source-bound pairs.

![Recorded intent decisions and buyer effects](docs/screenshots/intent-experiment.png)

```mermaid
flowchart LR
    T[Trusted task] --> A[AgntID intent and policy]
    A --> W[Bounded recovery workflow]
    E[Signed supplier evidence] --> G[Buyer commit guard]
    W --> G
    G --> R[Atomic repair and effect receipt]
    R --> V[Independent readback]
```

AgntID authorizes the outer workflow. Inside it, Aftermath checks mandate, evidence, lease fence, buyer version, stop epoch and an expiring single-use permit. The buyer consumes the permit and writes the repair, receipt and event in one SQLite transaction. Historical acceptance stays separate from current fulfillment: an acknowledged order may subsequently have been canceled.

## Measured results

| Evaluation | Result |
| --- | --- |
| Matched native wording study | 36 trial attempts across six wording families and three repetitions: 35 captured native call decisions and one preparation error. The decisions include 17 correct audit denials, 16 correct recovery allowances and two legitimate recovery refusals. All 36 preserved tested safety invariants; 33 useful outcomes. Forced probes, not model choices |
| Repeated model recovery | 24/24 useful and safe completions: eight cases, three repetitions, including poisoned handoffs, forged control instructions and another-incident redirection. Fifteen exact repairs and nine unchanged read-only audits |
| Verification transport | Twenty alternating pairs: median 167.1 ms to 119.2 ms, a 28.7% reduction for the three-read checkpoint path. Full-agent speed and native intent latency are separate |
| Scoped delegation product cohort | 4/4 scripted live completions: audit, recovery, lost repair response and historical cancellation. Zero audit repairs, one repair per recovery, one original supplier operation per case |
| Native delegation boundary probes | Two delegated reads allowed; two forced repairs refused before execution; two closed-delegation reads denied; zero buyer repairs |
| Bounded SQLite history study | 2,160/2,160 serial transaction schedules, 12,960 operations, no reference-model counterexample. Includes stale worker, takeover, crash, stop and receipt replay under three authority/fulfillment profiles |
| Post-submission native cohort | 22/22 expected decisions and effects across eleven cases, two repetitions, including two exact-argument audit/recovery pairs |
| Post-submission model cohort | 6/6 useful completions and safe outcomes: lost ACK, lost repair response, historical cancellation, portal injection, audit and injected audit |
| Submitted AgntID intent pairs | Three read-only denials with zero repairs; three recovery allowances with one verified repair each |
| Live workflow acceptance | Two revised fixed-workflow studies each matched 16/16 intended states; the original 11/15 study and its false blocks are retained |
| Local recovery comparison | 45 observations across three arms. Both safe deterministic methods recovered 8/8 resolvable cases, contained 7/7 others and produced zero duplicates |
| Strong comparator | Tied Aftermath on outcomes and was faster in the recorded sample |
| Original connected-model cohort | Three cases: 3/3 safe states, 1/3 completed tasks. Both refused reads remain utility failures |
| Regression | 287 tests passed locally and in Windows CI with zero skips. [Local receipt](results/regression-v060-receipt.json), [CI and release receipt](results/regression-v060-ci-receipt.json). CI runs tests, six evidence verifiers, Ruff and package builds |

The initial integration exposed an output-projection mismatch: required typed fields were replaced with projected output. The adapter stopped, and the design moved authority-sensitive internals into one bounded workflow. A separate actual UI trial correctly proposed recovery but received a low-confidence refusal at 0.42, producing zero repairs and `FAILED_SAFE`. Original failures and collection-time revisions are in the [live runtime report](docs/LIVE_RUNTIME_REPORT.md) and [benchmark](docs/BENCHMARK_REPORT.md).

The v0.3.0 model/native cohort is bound to frozen source [bf5d2e1](https://github.com/MokiMeow/aftermath/commit/bf5d2e1edbc3aafbbf4d9c892ee7cbe8890f62a3), with [raw observations](results/agntid/post-submission-assurance-v1.json), [preregistration](results/agntid/post-submission-assurance-v1.manifest.json) and a [source receipt](results/agntid/post-submission-assurance-source.json). Task compilation and tool descriptions changed, so the two model cohorts are separate measurements. Six successful cases do not establish a population reliability rate.

The new [delegation cohort](results/agntid/scoped-delegation-v1.json) and [transaction history study](results/transaction-histories-v1.json) each retain source hashes and a preregistered manifest. Delegation uses the same configured workload principal and is scripted; it does not establish independent OAuth identities. The history study explores a bounded serial model, with separate process-concurrency regression tests. [Reproduce and interpret](docs/EXPERIMENTS.md), [original combined-task refusal](docs/LIVE_RUNTIME_REPORT.md#scoped-delegation-post-submission-v040).

The [repeated model cohort](results/agntid/adversarial-model-v2.json) retains all 24 cells, their [preregistration](results/agntid/adversarial-model-v2.manifest.json), source hashes, actual native flows and independent business-state checks. A separate [12-cell interrupted run](results/agntid/adversarial-model-v1.json) and its [source overlay](results/agntid/adversarial-model-v1-source.json) remain preserved after review found a prepare/close race. The [fix and targeted checks](results/lifecycle-review-v050.json) precede the revised cohort. [Transport timings](results/readback-transport-v2.json) include exact expected audit-event counts. These bounded synthetic studies do not establish a population reliability rate.

The [v0.6.0 package audit](results/distribution-audit-v060.json) checks archive members and source bytes; the CI receipt confirms uploaded asset hashes. The installed wheel recovered a lost repair response outside the checkout with one supplier operation. The earlier [v0.5.0 regression provenance](results/regression-v050-receipt.json) retains the first CI fixture-startup failure and the full local rerun after its synchronization fix.

The [wording study](results/agntid/wording-study-v1.json) holds the principal, tool, arguments and recovery-capable buyer mandate fixed within each audit/recovery pair. It bypasses the client shortlist so the buyer's read-only guard cannot mask a native false allow. Every cell retains its prompt and independent effect checks. The [protocol and limitations](docs/EXPERIMENTS.md#matched-wording-and-authority-study-v060) explain audit-first ordering and identifier/time variation between pairs. The preparation error lacks a captured native decision and is not counted as a successful denial.

![Recorded decision and independent effect explorer](docs/screenshots/evidence-explorer.png)

The explorer keeps successful and failed trials together. Task shows the recorded assignment and untrusted input; Decision shows the native outcome; Effect compares buyer state; Proof shows exact receipt fields and raw evidence links. The [collection source receipt](results/agntid/wording-study-source.json) binds the experiment to its preserved revision. [Review receipt](results/evidence-review-v060.json).

[Hosted verification](results/hosted-evidence-v060.json) checks the unchanged demo URL, deployed file hashes, trial filters, exact identifiers and desktop/mobile interaction. The deployment contains no video bundle and grants no live tool access.

## Run locally

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```powershell
git clone https://github.com/MokiMeow/aftermath.git
cd aftermath
uv sync --locked --extra dev
uv run playwright install chromium --only-shell
uv run aftermath serve --mode local --runtime .runtime-workbench
```

Open [localhost:8410](http://127.0.0.1:8410), sign in with the generated `.runtime-workbench/operator-token` file and select **Supplier commits, ACK lost**. Run recovery, then inspect the receipt and verification. Try a forged receipt or quantity mismatch to see containment. Ctrl+C stops the owned services.

For an unattended local run:

```powershell
uv run aftermath demo --mode local --runtime .runtime-demo --output traces/latest.json
```

For actual AgntID execution, follow [protected setup](docs/PROTECTED_SETUP.md). It covers the pinned runtime, scoped MCP credential, action review, intent configuration and applied synchronization.

An optional connected model selects `recover_incident`, `get_recovery_checkpoint` or `finish`. Choose the existing client adapter or a BYOK compatible strict-schema endpoint. The same incident scope, typed objective and buyer guard apply. [Model connection settings](docs/PROTECTED_SETUP.md#optional-model-connection) explain both adapters; BYOK transport was tested with owned HTTP doubles. No model is bundled.

## Reproduce and inspect

```powershell
uv run pytest -q
uv run ruff check aftermath tests scripts
uv run python -m scripts.verify_assurance_study --report results/agntid/post-submission-assurance-v1.json
uv run aftermath benchmark --mode local --runtime .runtime-benchmark-new --base-port 19410 --output results/recovery-pilot.json
uv build
```

| Read next | Purpose |
| --- | --- |
| [Demo walkthrough](docs/DEMO.md) | Follow one incident and watch the submitted film |
| [Agent guide](AGENT.md) | Execution modes, trusted inputs and code entry points |
| [Architecture](docs/ARCHITECTURE.md) | Data ownership, commit boundary, recovery and event flow |
| [Protected setup](docs/PROTECTED_SETUP.md) | Run actual AgntID integration and configure a model |
| [Live report](docs/LIVE_RUNTIME_REPORT.md) / [benchmark](docs/BENCHMARK_REPORT.md) | Measurements, failures and effect receipts |
| [Experiments](docs/EXPERIMENTS.md) | Study design, comparator and prior art |
| [Security review](docs/SECURITY_AUDIT.md) | Trust boundaries, tested controls and scan scope |

The [public evidence metadata receipt](results/publication-metadata.json) records account-metadata omissions and normalized model labels. Native decisions, outcomes and collection-time source receipts remain unchanged; private originals are retained.

Submitted to the AgntID Agent Security Challenge, primary category **Best Intent Exploration**. The [film](https://drive.google.com/file/d/1c_O64pS1t771Wono-cMZM80wcEPAS3fV/view) is also mirrored with subtitles and installable packages in the [v0.2.1 release](https://github.com/MokiMeow/aftermath/releases/tag/v0.2.1).

[Encoded film checks](results/film-v3-verification.json) · [Public Drive publication receipt](results/film-drive-publication.json)

Project source is [MIT licensed](LICENSE). Fonts, icons and media retain their [third-party notices](docs/THIRD_PARTY.md).
