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

## Stronger direction: recovery under changing authority

Test whether task-aware gateway enforcement adds measurable value to an independently safe recovery system, while exact-once local effects survive crashes, stale worker leases, evidence conflicts and stop races. Persist three observations for each attempted action: gateway outcome, business admission, actual target effect. Report disagreements and unavailable evidence.

The central experiment is not whether an agent can match an acknowledgment. It is whether a legitimate-looking action remains admissible at commit, and which enforcement layer prevents each failure. Gateway acceptance can be correct while the business guard refuses stale authority. That is a boundary result, not automatically a vendor vulnerability.

The LLM is justified only where selecting evidence paths or interpreting heterogeneous layouts improves outcomes against an equal-access deterministic resolver. If it adds no measured value, use deterministic extraction and retain the agent for bounded investigation only. A fixed script must not be called an LLM agent.

## Five gates

| Gate | Current assessment | Decision |
|---|---|---|
| Novelty checked | Substantial overlap verified; the combined empirical claim is still unproven | Narrow the claim to evaluated recovery boundaries. |
| Essential sponsor | Real runtime access is blocked | Overall sponsor gate remains BLOCKED. Local results cannot satisfy it. |
| Uncertain measurable experiment | Intent utility/overblocking, authority races, and recovery cost are falsifiable | Preregister outcomes and collect null results too. |
| Practical problem | Ambiguous acknowledgments and exception workflows are supported by prior art | Use synthetic systems; actual customer demand remains unvalidated. |
| Clear 15-second demo | Lost acknowledgment, prevented duplicate, exact repair, source-labeled decision | Feasible design, not an existing demonstration. |

Adopt the direction provisionally. It improves experimental clarity and correctness without adding infrastructure. Reassess after minimal live integration; there is no blanket PASS or winning probability.

## Reuse and licensing

The AP2 repository displays Apache-2.0, Cloudflare Agents displays MIT, and the official Python MCP SDK displays MIT. The AgentDojo license file was opened, but its full terms need review before copying. Product documentation supplies context, not permission to copy product code. Harness reuse permission is unverified. The AgntID scanner explicitly has unresolved licensing. No third-party implementation was copied or installed.

Before any reuse: inspect the exact file license and pinned revision, preserve notices, check dependencies and install scripts, and respect Agentware provenance restrictions. No need to import a payment protocol or durable cloud platform for this local procurement MVP.
