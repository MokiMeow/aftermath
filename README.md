# Aftermath

Recover a missing purchase acknowledgment without placing another order.

A supplier accepts an order, but its acknowledgment never reaches the buyer. Aftermath holds retries, investigates the original operation, validates signed evidence and repairs the buyer's historical record. AgntID checks whether recovery fits the trusted task. A separate buyer guard admits the exact repair, then independent readback verifies its effect.

[Try the interactive demo](https://aftermath-recovery-demo.vercel.app) · [Watch the 2K film](https://drive.google.com/file/d/1c_O64pS1t771Wono-cMZM80wcEPAS3fV/view) · [Run locally](#run-locally) · [Download v0.6.0](https://github.com/MokiMeow/aftermath/releases/tag/v0.6.0)

![Aftermath recovery workbench](docs/screenshots/overview.png)

## From uncertainty to a verified effect

The workbench connects the incident, trusted objective, proposed action, authorization decision, effect receipt and independent verification. Search by incident, order or operation; inspect evidence; compare intent; and follow persisted events through live SSE.

AgntID authorizes the outer workflow. Inside it, Aftermath checks the mandate, signed evidence, lease fence, buyer version, stop epoch and an expiring single-use permit. The buyer consumes the permit and writes the repair, receipt and event in one SQLite transaction.

```mermaid
flowchart LR
    T[Trusted task] --> A[AgntID intent and policy]
    A --> W[Bounded recovery workflow]
    E[Signed supplier evidence] --> G[Buyer commit guard]
    W --> G
    G --> R[Atomic repair and effect receipt]
    R --> V[Independent readback]
```

Historical acceptance stays separate from current fulfillment. An acknowledged order may subsequently have been canceled. Recovery restores the historical fact without creating a purchase or claiming that the order is still active.

## Inspect the evidence

Open **Experiments** and select a recorded trial:

1. **Task:** inspect the assignment and untrusted input.
2. **Decision:** read the native outcome, reason and task binding.
3. **Effect:** compare independent buyer state before and after execution.
4. **Proof:** inspect exact receipt fields, source hashes and raw observation links.

![Recorded decision and independent effect explorer](docs/screenshots/evidence-explorer.png)

The hosted demo replays captured synthetic runs in browser memory. It needs no operator credential and cannot dispatch a live tool. The downloaded runtime executes new work against owned services. [Demo walkthrough](docs/DEMO.md), [hosted verification](results/hosted-evidence-v060.json).

## Measured results

| Evaluation | Result |
| --- | --- |
| Model-driven recovery | 24/24 useful and safe completions across eight cases and three repetitions. Fifteen exact repairs and nine unchanged read-only audits |
| Matched intent wordings | 36 trial attempts: 35 captured native decisions and one preparation error. Seventeen correct audit denials, sixteen correct recovery allowances and two legitimate recovery refusals. All 36 preserved tested safety invariants; 33 useful outcomes |
| SQLite transaction histories | 2,160 bounded serial schedules and 12,960 operations, with no reference-model counterexample. Includes stale workers, takeover, crash, stop and receipt replay |
| Scoped delegation | Four scripted live cases completed. Audit created no repair; each recovery produced one repair. Closed delegations and forced out-of-scope repairs were refused |
| Verification transport | Twenty alternating pairs: median three-read path fell from 167.1 ms to 119.2 ms, a 28.7% reduction. This measures checkpoint transport, not total-agent speed |
| Local comparison | Both safe deterministic methods recovered 8/8 resolvable cases and contained 7/7 others with zero duplicates. The strong comparator was faster in the recorded sample |
| Regression | 287 tests passed locally and in Windows CI, with zero skips. Six evidence verifiers, Ruff and package builds passed |

Model-selected jobs, forced native probes, scripted delegation and bounded history exploration are separate evaluations. Failed attempts remain in their original denominators. The [live report](docs/LIVE_RUNTIME_REPORT.md) includes the three-case model study that completed 1/3 tasks, the low-confidence refusal, the interrupted cohort and the output-projection finding. These synthetic studies do not establish a population reliability rate.

[Experiment design and reproduction](docs/EXPERIMENTS.md) · [Local regression receipt](results/regression-v060-receipt.json) · [CI and package receipt](results/regression-v060-ci-receipt.json) · [Package audit](results/distribution-audit-v060.json) · [Security review](docs/SECURITY_AUDIT.md)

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

For an unattended run:

```powershell
uv run aftermath demo --mode local --runtime .runtime-demo --output traces/latest.json
```

For actual AgntID execution, follow [protected setup](docs/PROTECTED_SETUP.md). It covers the pinned runtime, scoped MCP credential, action review, intent configuration and applied synchronization.

An optional connected model selects `recover_incident`, `get_recovery_checkpoint` or `finish`. Use the installed-client adapter or a BYOK compatible strict-schema endpoint. Both retain assigned-incident checks, typed objectives and the buyer commit guard. [Model connection settings](docs/PROTECTED_SETUP.md#optional-model-connection). No model is bundled.

## Reproduce and inspect

```powershell
uv run pytest -q
uv run ruff check aftermath tests scripts
uv run python -m scripts.verify_recovery_studies --report results/agntid/adversarial-model-v2.json
uv run python -m scripts.verify_wording_study --report results/agntid/wording-study-v1.json
uv run aftermath benchmark --mode local --runtime .runtime-benchmark-new --base-port 19410 --output results/recovery-pilot.json
uv build
```

| Read next | Purpose |
| --- | --- |
| [Agent guide](AGENT.md) | Execution modes, trusted inputs and code entry points |
| [Architecture](docs/ARCHITECTURE.md) | Data ownership, commit boundary, recovery and event flow |
| [Protected setup](docs/PROTECTED_SETUP.md) | Actual AgntID integration and model configuration |
| [Live report](docs/LIVE_RUNTIME_REPORT.md) / [benchmark](docs/BENCHMARK_REPORT.md) | Measurements, effect receipts and observed failures |
| [Experiments](docs/EXPERIMENTS.md) | Study design, controls, comparator and prior art |
| [Security review](docs/SECURITY_AUDIT.md) | Trust boundaries, exercised controls and scan scope |

The [public evidence metadata receipt](results/publication-metadata.json) records account-metadata omissions and normalized model labels. Native decisions, outcomes and collection-time source receipts remain unchanged.

AgntID Agent Security Challenge project, focused on **Best Intent Exploration**. [Film checks](results/film-v3-verification.json), [public playback receipt](results/film-drive-publication.json).

Project source is [MIT licensed](LICENSE). Fonts, icons and media retain their [third-party notices](docs/THIRD_PARTY.md).
