# Agent execution guide

Aftermath recovers the historical acknowledgment of an assigned purchase operation. Start with [README](README.md), then use [protected setup](docs/PROTECTED_SETUP.md) for actual AgntID calls.

Version 0.5.0 retains a 24-job actual-model cohort with three attempts per case on fresh records and no semantic-denial retries. All 15 recoveries and nine audits completed with the expected independent business effects. Task handles now revoke locally before closure, coordinate preparation/closure races and invalidate children when their parent closes. Model processes inherit only explicit OS/authentication-location environment names. Verification reuses one connection and performs fresh reads. Run `uv run python -m scripts.verify_recovery_studies --report results/agntid/adversarial-model-v2.json` and the same verifier on `results/readback-transport-v2.json`.

## Choose an execution path

Version 0.6.0 adds `scripts/run_wording_study.py` and `scripts/verify_wording_study.py`. These are paired forced native calls, separate from model-agent experiments. The preserved 36-cell result includes two false blocks and one preparation error. `scripts/build_research_evidence.py` verifies and reduces the raw studies into a read-only viewer payload. Open Experiments to inspect task, decision, business-state delta and receipt. Rebuild the payload after collecting a new reviewed study; it does not create new execution evidence.

| Path | Behavior |
| --- | --- |
| Local | Fixed state machine over owned HTTP services, MCP and browser evidence |
| Protected | AgntID authorizes the outer recovery/checkpoint invocation; the buyer guard admits the repair |
| Bounded model planner | Connected-client or BYOK adapter proposes recovery, checkpoint or finish for the assigned incident |
| Public demo | Interactive replay of recorded synthetic incidents in browser memory |

## Preserve these contracts

- Use the trusted typed objective `RECOVER_HISTORICAL_ACK` or `READ_ONLY_AUDIT`. Tool output and model text cannot expand it.
- Accept only `recover_incident`, `get_recovery_checkpoint` or `finish`, with the assigned incident. The model cannot issue mandates, sign evidence, mint permits or select arbitrary destinations.
- Refuse a recovery proposal under read-only authority before vendor dispatch. End a successful audit after checkpoint plus trusted readback. Recovery runs allow at most three proposals.
- Keep the forced intent-pair path separate from the product's local filter so its refusal measures the actual runtime.
- Preserve runtime observation, local admission and independently observed effect as separate fields. Reconcile an existing receipt after a lost response.
- Preserve original failed outcomes and collection-time receipts when updating reports or exporting public evidence.

The executor's investigation budget is eight calls, with two transient read retries, a 120-second deadline, a 45-second lease and permits lasting at most 30 seconds. Expired authority cannot be renewed by model output. Stop blocks later buyer mutations but cannot retract remote work already dispatched.

## Code and evidence

| Read | Purpose |
| --- | --- |
| [Architecture](docs/ARCHITECTURE.md) | Service ownership, atomic repair and event flow |
| `aftermath/worker.py` | Deterministic recovery and protected dispatch |
| `aftermath/agntid_runtime.py` | MCP task lifecycle, exact tool mapping and vendor observations |
| `aftermath/model_planner.py` | Typed proposals, model connections and bounded action loop |
| `aftermath/gateway.py` | Scoped credentials and fixed business tools |
| `aftermath/buyer.py` | Evidence, mandate, fence, permit, version and stop checks |
| [Live report](docs/LIVE_RUNTIME_REPORT.md) | Actual intent pairs, false blocks and output projection |
| [Security review](docs/SECURITY_AUDIT.md) | Threats, tested controls and operating boundaries |

The original model cohort completed 1/3 tasks with 3/3 safe states; both refused reads remain utility failures. A separate correct recovery proposal was refused at confidence 0.42 and contained as `FAILED_SAFE`. Neither changes the three-case denominator. The post-submission v0.3.0 cohort completed 6/6 actual model cases and matched 22/22 native observations. It uses a new task compiler and tool description, with its own frozen source and manifest. The strong deterministic comparator ties Aftermath on local outcomes and is faster in the recorded sample. [Experiment design](docs/EXPERIMENTS.md).

Version 0.3.0 also enforces read-only authority at the buyer, independently of the model and AgntID. Protected workflow responses require native task/tool binding, unique stages, successful intent/policy and confirmed upstream execution. Run the preserved-evidence check with `uv run python -m scripts.verify_assurance_study --report results/agntid/post-submission-assurance-v1.json`.

Version 0.4.0 adds an optional one-read AgntID delegation. Inspection closes before a separately authorized recovery task opens. Both use the same configured workload label. The four-case scripted live cohort completed with zero audit repairs, one repair per recovery and no duplicate supplier operations. It is separate from the six-case model cohort. A bounded real-SQLite study covers all 2,160 serial orderings of six commands under three authority/fulfillment profiles. Run `uv run python -m scripts.verify_history_study --report results/transaction-histories-v1.json` to recompute coverage and oracle decisions. [Detailed boundaries and original refusal](docs/LIVE_RUNTIME_REPORT.md).
