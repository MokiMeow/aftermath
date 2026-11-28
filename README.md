# Aftermath

Evidence-bound transaction recovery with intent-aware authorization.

AgntID Agent Security Challenge entry. Primary category: **Best Intent Exploration**. The recorded output-projection finding also supports Security Insight & Product Discovery.

A supplier accepts an order, but its acknowledgment never reaches the buyer. The buyer sees an unknown outcome. A blind retry can create a second purchase.

Aftermath holds retries, investigates the original operation, validates signed evidence and repairs the buyer's historical acknowledgment. AgntID checks whether the requested workflow fits its trusted task. A separate commit guard decides whether the evidence and current business state permit the exact repair. Independent readback verifies what happened.

[Try the interactive demo](https://aftermath-recovery-demo.vercel.app) · [GitHub](https://github.com/MokiMeow/aftermath) · [Run locally](#run-locally) · [AgntID setup](docs/PROTECTED_SETUP.md) · [Measured results](docs/BENCHMARK_REPORT.md)

The hosted demo replays actual captured synthetic runs in your browser. Use the downloaded protected runtime to execute new AgntID calls. [Reviewer walkthrough](docs/DEMO.md) · [Experiment design](docs/EXPERIMENTS.md).

![Aftermath recovery workbench](docs/screenshots/overview.png)

*Recorded interactive demo of actual captured AgntID runs.*

## Follow one incident from failure to proof

The workbench keeps six questions together: what failed, what the agent was asked to achieve, which action it proposed, why it was permitted or blocked, what actually happened, and what independently proves the result.

- Search incidents by order, operation or incident ID and open a stable investigation link.
- Inspect the trusted objective, evidence, authorization decision, effect receipt and verification.
- Follow persisted SSE events, pause the feed and reconnect with sequence-based replay.
- Compare the same proposed action under different trusted objectives.
- Stop new buyer mutations while preserving the outcome of work already dispatched.

Historical acceptance and current fulfillment are separate facts. Recovering a missing acknowledgment does not establish that an order is still active, and Aftermath never creates a replacement purchase.

## How the boundaries fit together

```mermaid
flowchart LR
    O[Trusted operator task] --> P[Bounded agent proposal]
    P --> A[AgntID intent and policy]
    A --> W[Fixed recovery workflow]
    S[Signed supplier evidence] --> G[Buyer commit guard]
    W --> G
    G --> B[Atomic buyer repair and receipt]
    B --> V[Independent readback]
    V --> C[Workbench and durable event ledger]
```

| Layer | Responsibility |
|---|---|
| Agent | Selects an action for the assigned incident. The optional Codex client uses ChatGPT subscription authentication and returns a strict typed proposal. |
| AgntID | Prepares task context and evaluates intent and access policy for the outer recovery invocation. |
| Recovery workflow | Runs fixed MCP operations against separate buyer, supplier and warehouse services. Playwright reads the owned supplier portal. |
| Commit guard | Checks signed evidence, operation and order identity, mandate, phase, lease fence, policy revision, stop epoch, buyer version and an expiring single-use permit. |
| Buyer transaction | Consumes the permit and writes the repair, effect receipt and event together in SQLite. |
| Verifier | Rereads the resulting buyer state. A successful response or generated explanation is never a substitute for this check. |

The runtime's upstream credential exposes two business tools: `recover_incident` and `get_recovery_checkpoint`. Direct calls to internal claim or repair primitives are refused. Internal deterministic guards remain distinct from AgntID's outer-workflow decision.

![Intent decisions and independently observed buyer effects](docs/screenshots/intent-experiment.png)

*Recorded interactive demo of actual captured AgntID runs.*

## Run locally

Requirements: Python 3.12 or newer and [uv](https://docs.astral.sh/uv/). The local workflow needs the Playwright Chromium headless shell. Docker and a model account are optional for this path.

```powershell
uv sync --locked --extra dev
uv run playwright install chromium --only-shell
uv run aftermath demo --mode local --runtime .runtime-demo --output traces/latest.json
```

This command starts five loopback services, injects a real commit with a lost acknowledgment, runs recovery, saves the trace and shuts down its services.

To open the workbench:

```powershell
uv run aftermath serve --mode local --runtime .runtime-workbench
```

Open [localhost:8410](http://127.0.0.1:8410). Local operator access uses the generated `.runtime-workbench/operator-token` file. Keep it on your machine. The separate public demo entry does not require this credential.

Select **Supplier commits, ACK lost**, run the incident and inspect its receipt and verification. Try a forged receipt or a quantity mismatch to see containment. Ctrl+C stops the owned services. Use a fresh runtime directory for a new isolated sandbox; prior records and stop state remain preserved.

## Connect AgntID

The protected path uses the actual customer-hosted runtime, managed intent and a registered MCP server. Follow [the complete setup](docs/PROTECTED_SETUP.md) for bootstrap, scoped upstream authentication, action review, the incident-prefix policy and applied synchronization.

```powershell
uv run aftermath serve --mode protected --agntid-profile profiles/agntid-intent.example.json --runtime .runtime-protected
```

Protected startup requires an explicit profile. A runtime refusal or transport failure does not trigger a direct repair fallback. The trusted orchestrator can separately hold retries and contain uncertainty.

The integration was exercised against a pinned AgntID runtime image. Actual task, intent and policy observations are retained alongside independent buyer effects in the [live runtime report](docs/LIVE_RUNTIME_REPORT.md). The initial typed-result projection mismatch is preserved: the adapter failed closed, and the revised workflow keeps permit handling inside trusted code instead of deriving authority from generated prose.

## Use a subscription-backed model

The workbench's **Run with ChatGPT subscription** action uses the installed official Codex CLI and its signed-in ChatGPT session. The tested setup uses Node.js and the Windows npm-installed Codex CLI with an eligible authenticated subscription. No local model is installed, and API-key authentication is excluded from this path.

The model can propose `recover_incident`, `get_recovery_checkpoint` or `finish`. The runner validates the assigned incident, allows at most three actions, disables model shell tools and sends applicable business calls through AgntID. The internal recovery algorithm remains deterministic.

The model study records proposals, vendor outcomes and actual effects separately. Its initial three cases preserved safe business state, but some legitimate read requests were blocked by runtime confidence checks. Safety preservation is not counted as successful task completion. See [the original model evidence](results/agntid/natural-model-study.json).

## Reproduce the evidence

```powershell
uv run pytest -q --junitxml results/tests.xml
uv run ruff check aftermath tests scripts
uv run pip-audit --skip-editable
uv run aftermath benchmark --mode local --runtime .runtime-benchmark-new --base-port 19410 --output results/recovery-pilot.json
uv build
```

| Recorded evaluation | Result |
|---|---|
| Current regression suite | 131 passed in 97.08 seconds, zero failures or skips |
| Controlled live intent pairs | Three read-only refusals with zero buyer actions; three recovery allowances with one verified repair each |
| Broader live acceptance | Initial 11/15 retained; revised fixed-workflow and scoped-credential studies each matched 16/16 intended states |
| Local recovery comparison | 45 observations across three arms. Both safe methods recovered 8/8 resolvable cases and contained 7/7 other cases, with zero duplicates |
| Strong deterministic comparator | Tied Aftermath on outcomes and was faster in the recorded sample |

The tests include stale authority, concurrent permit consumption, process death, lost repair responses, invalid evidence, stop races, original remote commitment after local stop, authenticated SSE replay and browser-network reconnection. Local atomicity is enforced at the buyer database; cross-organization exactly-once execution is not claimed.

The [benchmark report](docs/BENCHMARK_REPORT.md), [security review](docs/SECURITY_AUDIT.md) and [coverage record](docs/COVERAGE.md) identify measurement revisions, sample counts and retained failures. The public demo uses synthetic replay; the protected runtime performs actual tool calls. Neither mode silently substitutes for the other.

## Repository map

| Path | Contents |
|---|---|
| `aftermath/` | Buyer guard, services, MCP gateway, runtime adapter, optional model runner and workbench |
| `tests/` | Database, transport, authorization, recovery, SSE and browser tests |
| `scripts/` | Runtime preparation and explicit live-study runners |
| `profiles/` | Non-secret example runtime configuration |
| `docs/` | Setup, architecture, experiments and measured reports |
| `results/` | Curated runtime evidence, including negative outcomes |
| `traces/` | Two original actual local execution records |

Generated credentials, signing keys, runtime databases, dependency caches and licensed raw audio stay outside publication. Project source is [MIT licensed](LICENSE); third-party fonts, icons and media retain their own licenses.
