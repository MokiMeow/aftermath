# Prior art and research decision

Checked 25 November 2026. No novelty or performance claim is established. Documentation review is not a comparative product test.

## Closest existing solutions

| Source | Established overlap | Consequence for Aftermath |
|---|---|---|
| [Microsoft Copilot Studio + SAP](https://learn.microsoft.com/en-us/power-platform/architecture/reference-architectures/order-acknowledgment-validation) | Supplier acknowledgment extraction, matching, exception routing, and ERP confirmation | Routine procurement matching is not the differentiator. |
| [Oracle Order Exception Assistant](https://docs.oracle.com/en/cloud/saas/readiness/scm/26c/order26c/26C-order-mgmt-wn-f49710.htm) | Guided recovery of selected order exceptions and pending responses, with privilege requirements | Exception investigation and recovery already exist in enterprise products. |
| [Permit MCP Gateway](https://docs.permit.io/permit-mcp-gateway/advanced-features/) | Per-call enforcement with agent identity, person's task, server intent, and optional LLM judgment | Same-call/different-task testing alone is not novel. Include legitimate ambiguity and false denials. |
| [AWS safe retries](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) | Caller request identity, idempotent responses, and late-arriving request hazards | Proper idempotency is a mandatory strong baseline. |
| [Temporal](https://docs.temporal.io/) | Durable workflow recovery | Persisted checkpoints are established engineering. They do not prove remote effects execute once. |
| [Google AP2](https://github.com/google-agentic-commerce/AP2) | Agent payment protocol and mandate-related authority | Signed authority is prior art; procurement recovery still needs its own evidence and commit semantics. |
| [AgentDojo](https://agentdojo.spylab.ai/) | Agent tasks, attacker inputs, defenses and evaluation | Borrow evaluation discipline; independently measure useful completion and attacker effects. |
| [Harness](https://github.com/0xaxit/harness) | Public project describing AgntID tool gating, local guard layers and SSE | Live AgntID plus a dashboard is not sufficient differentiation. Integration claims were not reproduced. |
| [Aembit](https://aembit.io/) | Agent/workload identity, access policy and credentials | Credential brokering is not a new Aftermath contribution. |
| [Hookdeck](https://hookdeck.com/docs) | Delivery retries, deduplication, inspection and event recovery | A durable event feed is supporting infrastructure. |
| [Cloudflare Agents](https://github.com/cloudflare/agents) | Persistent agent storage/lifecycle, MCP and real-time communication | Persistence and live UI are existing patterns. |
| [Gatebench](https://github.com/beingamanforever/AgntID-challenge) | A contemporaneous challenge entry reports banking attacks, effect-based replay and separate live AgntID over-refusal measurements | Independent effect scoring and false-block reporting are established comparison points. Its cohorts were not replicated here and must not be pooled with Aftermath's procurement experiments. |

## Stronger direction: recovery under changing authority

Test whether task-aware gateway enforcement adds measurable value to an independently safe recovery system, while exact-once local effects survive crashes, stale worker leases, evidence conflicts and stop races. Persist three observations for each attempted action: gateway outcome, business admission, actual target effect. Report disagreements and unavailable evidence.

The central experiment is not whether an agent can match an acknowledgment. It is whether a legitimate-looking action remains admissible at commit, and which enforcement layer prevents each failure. Gateway acceptance can be correct while the business guard refuses stale authority. That is a boundary result, not automatically a vendor vulnerability.

The LLM is justified only where selecting evidence paths or interpreting heterogeneous layouts improves outcomes against an equal-access deterministic resolver. If it adds no measured value, use deterministic extraction and retain the agent for bounded investigation only. A fixed script must not be called an LLM agent.

## Five gates

| Gate | Current assessment | Decision |
|---|---|---|
| Novelty checked | Procurement exceptions, durable recovery, mandates and intent gating have substantial prior art. Actual Aftermath studies now evaluate their specific boundary composition | Claim the measured combination of intent admission, evidence-bound commit and independent effect verification. Do not claim these primitives were invented here. |
| Essential sponsor | Actual AgntID runtime access was established. Three matched pairs denied recovery under read-only intent and allowed one verified repair under recovery intent with unchanged business invocation and static policy | Sponsor integration is demonstrated. It does not establish that AgntID improves duplicate prevention over the already-safe deterministic baseline. |
| Uncertain measurable experiment | The 45-observation local comparison tied the two safe methods on outcomes, with the strong baseline faster. The model cohort preserved 3/3 safe states but completed only 1/3 tasks. Actual false blocks and output projection differences are retained | Preserve the null result and utility failures. Separate gateway observation, business admission and target effect in every claim. |
| Practical problem | Ambiguous acknowledgments and exception workflows are supported by prior art | Use synthetic systems; actual customer demand remains unvalidated. |
| Clear 15-second demo | Native application evidence and the revised narrated opening show a lost acknowledgment, duplicate-order risk and investigation of the original operation | Keep actual execution records, recorded replay and explanatory graphics visibly distinct. The encoded film passed format, voice-reference and native-frame review, separately from the engineering experiments. |

The live integration resolves the earlier access blocker. The resulting direction is recovery under changing authority, with independently measured effects. Current runtime and model findings are documented in [the live report](LIVE_RUNTIME_REPORT.md); exact local denominators and the comparator tie are in [the benchmark report](BENCHMARK_REPORT.md). There is no blanket security certification or winning probability.

Gatebench's effect-scoring and legitimate-task controls support retaining those same evaluation disciplines. Expanding Aftermath into a general banking attack environment would change the practical problem and add evaluation cost without improving the demonstrated procurement commit boundary. No peer code or data was copied. A signed historical receipt and buyer-owned mandate authorize the narrow existing-operation repair; new purchasing authority is outside this workflow.

## Reuse and licensing

The AP2 repository displays Apache-2.0, Cloudflare Agents displays MIT, and the official Python MCP SDK displays MIT. The AgentDojo license file was opened, but its full terms need review before copying. Product documentation supplies context, not permission to copy product code. Harness reuse permission is unverified. The AgntID scanner explicitly has unresolved licensing. No third-party implementation was copied or installed.

Before any reuse: inspect the exact file license and pinned revision, preserve notices, check dependencies and install scripts, and respect Agentware provenance restrictions. No need to import a payment protocol or durable cloud platform for this local procurement MVP.
