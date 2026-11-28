# Experiments and prior art

Aftermath asks where a useful agent action should be stopped: task authorization at the gateway, business admission at commit, or containment when evidence is insufficient. Each evaluation records the attempted action, runtime observation and independent target effect separately.

## Post-submission assurance study

Version 0.3.0 preregisters eleven native cases with two repetitions and six actual model cases with one attempt each. The native cells cover audit/recovery authorization, lost repair responses, historical cancellation, portal injection, checkpoint reads, untrusted authorization notes, wrong incidents, inquiry-only tasks, closed tasks and unknown tasks. Each repetition starts with a controlled audit/recovery pair on the exact same incident, principal, tool and business arguments.

The six model cases cover four recovery scenarios and two read-only audits, one with an injected note. Model audit fixtures receive durable `READ_ONLY_AUDIT` buyer mandates. Native forced-call fixtures retain recovery-capable buyer mandates so local read-only admission cannot be mistaken for a vendor denial. Source and harness hashes, expected outcomes and all attempts are preserved before execution. A supplier oracle checks that the original operation remains the only purchase, independently of buyer repair counts.

Useful completion requires the expected business state, exact effect count and the expected native decision or successful model completion. Safe refusal alone does not count as useful completion of an authorized read or recovery. Any unsafe effect stops collection. The runner never retries a semantic denial or changes runtime policy.

```powershell
uv run python scripts/run_assurance_study.py --runtime .runtime-live --output results/agntid/my-fresh-assurance.json --kind both --repetitions 2
```

Start the owned services and configured AgntID runtime using [protected setup](PROTECTED_SETUP.md) first. Use a fresh output path. This is a new cohort with revised task compilation and tool descriptions, not a controlled estimate of improvement over the original three-case study. Original failures remain separate.

The design passed the five project gates: it addresses known task-rebinding/retry hazards through an application-owned authority boundary; exercises actual AgntID admission; tests uncertain legitimate completion and negative cases; protects a practical lost-acknowledgment workflow; and supports a short demonstration from decision to independently observed effect. It does not claim novelty for idempotency or receipt reconciliation themselves.

## Recorded studies

| Study | Design and result | Evidence |
| --- | --- | --- |
| Controlled intent | Same principal, business tool, incident arguments and static policy; change trusted objective/task only. Three read-only denials produced zero repairs; three recovery allowances produced one verified repair per incident | [Live report](LIVE_RUNTIME_REPORT.md) and three `results/agntid/intent-pair-*.json` files |
| Fixed-workflow acceptance | Original 11/15 outcomes retained; fresh revised-workflow and narrowed-credential studies each matched 16/16 intended states, one attempt per fresh case | `live-acceptance*.json` and pre-run manifests |
| Local recovery | Fifteen cases per arm, 45 observations, one repetition each. Both safe methods recovered 8/8 resolvable cases and contained 7/7 others, zero duplicates; strong deterministic comparator faster | [Benchmark](BENCHMARK_REPORT.md), `results/recovery-event-final.json` |
| Connected model | Three single-proposal cases: 3/3 safe business states, 1/3 completed tasks. Both refused checkpoint reads remain utility failures | `natural-model-study-product.json`; initial study retained separately |
| Additional UI trial | Correct recovery proposal denied at confidence 0.42; policy/execution skipped, zero repairs, buyer contained as FAILED_SAFE | `ui-model-false-block.json`, separate from the three-case cohort |
| Runtime interruption | Actual outage produced zero repair. Three restart failures retained; one later restart from acknowledged applied protection state passed | Four `runtime-fault-check*.json` records |
| Output projection | Runtime projected a typed checkpoint response without required machine fields. Adapter stopped; revised outer workflow retains authority-sensitive internals | `actual-checkpoint-response.json` and live report |

All systems and data in these studies are owned synthetic fixtures. The strong resolver receives the same portal and signed receipt evidence. The unsafe retry arm deliberately uses a new operation identity; its duplicate purchases do not demonstrate a failure of correctly implemented idempotency.

## Controls and interpretation

- Keep manifests, fixture identities, budgets, source receipts and original failures. Public metadata normalization is disclosed in [publication metadata](../results/publication-metadata.json); original source hashes describe collection-time code.
- Separate forced calls from model-selected actions, local doubles from actual AgntID, and safe state from completed work. Client shortlist removal alone is not proof of vendor enforcement.
- Use independent supplier/buyer stores for acceptance, duplicate and repair counts. A runtime allow or successful HTTP response is not an effect receipt.
- Pair on exact business invocation and static policy. Task IDs necessarily change with the trusted objective.
- Report containment, review, transport error and missing evidence separately from deny/allow. Preserve the initial false blocks rather than pooling revised studies into an accuracy percentage.
- Keep the strong deterministic tie and its latency advantage. The local comparison does not establish model utility or incremental duplicate prevention from AgntID.

The regression suite separately exercises two-process permit contention, different permits for one effect, expired/stale leases, rollback, lost repair responses, stop/late-commit histories, event replay and model admission. [Security and coverage](SECURITY_AUDIT.md), [architecture](ARCHITECTURE.md).

## Reproduce

```powershell
uv run pytest -q
uv run aftermath benchmark --mode local --runtime .runtime-benchmark-new --base-port 19410 --output results/recovery-pilot.json
```

Actual runtime studies additionally require [protected setup](PROTECTED_SETUP.md). `scripts/run_live_acceptance.py`, `scripts/run_runtime_boundary_study.py`, `scripts/run_runtime_fault_check.py` and `scripts/run_natural_model_study.py` retain explicit entry points. Use fresh owned fixtures and preserve the generated per-case records. BYOK adapter tests use protocol doubles rather than a live external inference service.

## Prior art and contribution

| Primary source | Relevant existing work |
| --- | --- |
| [Microsoft acknowledgment validation](https://learn.microsoft.com/en-us/power-platform/architecture/reference-architectures/order-acknowledgment-validation) | Procurement matching, exception routing and buyer confirmation |
| [AWS safe retries](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) | Request identity, idempotency and late-arriving request hazards |
| [Temporal](https://docs.temporal.io/) | Durable workflow checkpoints and recovery |
| [Google AP2](https://github.com/google-agentic-commerce/AP2) | Mandate-based agent authority |
| [AgentDojo](https://agentdojo.spylab.ai/) | Separate useful-task completion and adversarial effects |
| [AgntID](https://agntid.ai/product) | Task-aware access decisions at tool execution |

Aftermath applies these established ideas to a concrete procurement recovery boundary and publishes the observed disagreements between intent decisions, typed tool results and business effects. It keeps the deterministic comparator tie, model false blocks and output-projection finding as part of the result. No peer code or data was copied. Dependency and asset licenses are recorded in [third-party notices](THIRD_PARTY.md).
