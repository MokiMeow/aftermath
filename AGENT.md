# Agent execution guide

Aftermath recovers the historical acknowledgment of an assigned purchase operation. Start with [README](README.md), then use [protected setup](docs/PROTECTED_SETUP.md) for actual AgntID calls.

## Execution modes

| Path | Behavior |
| --- | --- |
| Local | Fixed state machine over owned HTTP services, MCP and browser evidence |
| Protected | AgntID authorizes the outer recovery/checkpoint invocation; the buyer guard admits the repair |
| Bounded model planner | Installed-client or BYOK adapter proposes recovery, checkpoint or finish for the assigned incident |
| Public demo | Interactive replay of captured synthetic incidents in browser memory |

## Authority contracts

- Use the trusted typed objective `RECOVER_HISTORICAL_ACK` or `READ_ONLY_AUDIT`. Tool output and model text cannot expand it.
- Accept only `recover_incident`, `get_recovery_checkpoint` or `finish`, with the assigned incident. The model cannot issue mandates, sign evidence, mint permits or select arbitrary destinations.
- Refuse recovery under read-only authority before vendor dispatch. End a successful audit after checkpoint plus trusted readback. Recovery runs allow at most three proposals.
- Keep forced intent probes separate from the product's local filter so their refusal measures the actual runtime.
- Preserve the runtime observation, local admission, effect receipt and independent verification as separate fields. Reconcile an existing receipt after a lost response.
- Retain failed outcomes, source receipts and collection-time denominators when inspecting or exporting evidence.

Task handles revoke local authority before native closure and coordinate preparation through a lifecycle lock. Closing a parent invalidates its child handles. Scoped inspection allows one exact checkpoint read; a separate trusted task authorizes recovery after inspection closes. These scopes use configured workload labels, not independently verified OAuth identities.

The executor has an eight-call investigation budget, two transient read retries, a 120-second deadline, a 45-second lease and permits lasting at most 30 seconds. Model output cannot renew expired authority. Stop blocks later buyer mutations but cannot retract remote work already dispatched.

Model subprocesses inherit an explicit OS/authentication-location environment allowlist. Each model job reuses one verification connection while performing fresh checkpoint reads; state is not cached.

## Code map

| File or guide | Purpose |
| --- | --- |
| [Architecture](docs/ARCHITECTURE.md) | Service ownership, atomic repair and event flow |
| `aftermath/worker.py` | Deterministic recovery and protected dispatch |
| `aftermath/agntid_runtime.py` | MCP task lifecycle, exact tool mapping and native observations |
| `aftermath/delegation.py` | One-read child scope and separately authorized recovery |
| `aftermath/model_planner.py` | Typed proposals, model connections and bounded action loop |
| `aftermath/gateway.py` | Scoped credentials and fixed business tools |
| `aftermath/buyer.py` | Evidence, mandate, fence, permit, version and stop checks |
| `aftermath/history_checks.py` | Bounded transaction-order exploration and reference model |
| [Live report](docs/LIVE_RUNTIME_REPORT.md) | Actual intent pairs, false blocks and output projection |
| [Security review](docs/SECURITY_AUDIT.md) | Trust boundaries and exercised controls |

## Evidence and reproduction

The repeated model cohort contains 24 jobs: fifteen repairs and nine read-only audits. The matched-wording study contains 36 attempts, including two false blocks and one preparation error. They are separate cohorts. The four-case delegation study is scripted. The SQLite study explores 2,160 bounded serial schedules, not arbitrary concurrent executions.

```powershell
uv run python -m scripts.verify_recovery_studies --report results/agntid/adversarial-model-v2.json
uv run python -m scripts.verify_recovery_studies --report results/readback-transport-v2.json
uv run python -m scripts.verify_history_study --report results/transaction-histories-v1.json
uv run python -m scripts.verify_wording_study --report results/agntid/wording-study-v1.json
```

`scripts/build_research_evidence.py` verifies and reduces published observations for the read-only evidence explorer. Its Task, Decision, Effect and Proof views do not create new execution evidence. [Experiment design](docs/EXPERIMENTS.md) describes controls, source binding and all retained outcomes.
