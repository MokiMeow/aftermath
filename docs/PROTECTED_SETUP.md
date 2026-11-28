# Protected setup

The local-only path in README needs no vendor account. This path requires Docker Desktop, an AgntID account, organizer-enabled managed intent, and an authorized bootstrap. The fixed recovery workflow needs no connected planner. An optional bounded model planner uses a separately configured model connection. No local model is bundled or required.

The v0.4.0 wheel was executed outside the source checkout on the lost-repair-response case: RECOVERED, one supplier operation. Both archives were checked against source bytes and contain no private runtime files. [Distribution audit](../results/distribution-audit-v040.json), [execution trace](../results/wheel-v040-smoke.json).

For scoped inspection, prepare the same two workflow actions, including delegation control tools. With the stack and reviewed runtime running, use a trusted incident identifier and a fresh output path:

```powershell
uv run python -m scripts.run_delegated_recovery --runtime .runtime-protected --incident inc_example --objective READ_ONLY_AUDIT --output traces/delegated-audit.json
uv run python -m scripts.run_delegated_recovery --runtime .runtime-protected --incident inc_example --objective RECOVER_HISTORICAL_ACK --output traces/delegated-recovery.json
```

Choose the objective from the buyer's existing mandate. A read-only mandate cannot be upgraded by the second command. The child can read one assigned checkpoint; recovery uses a separate root task after inspection closes. Each run has a 180-second overall deadline. This path is deterministic orchestration and requires no inference provider. Reproduce the four-case synthetic cohort with `uv run python -m scripts.run_delegation_study --runtime .runtime-protected --output results/delegation-new.json`.

After runtime restart or tool rediscovery, verify applied policies and both business actions in the native catalog. The owned evaluation encountered a healthy HTTP endpoint with only control tools exposed. Re-reviewing the same two source-checked actions and synchronizing the unchanged Medium profile restored the business catalog. Do not weaken policy or interpret catalog absence as a native intent decision.

1. Run `uv sync --locked --extra dev` and `uv run playwright install chromium --only-shell`.
2. Initialize an owned sandbox: `uv run aftermath init --runtime .runtime-protected`.
3. Start Docker Desktop. Run `uv run python scripts/prepare_agntid.py --runtime .runtime-protected` before starting the app services. This narrows the installed backend credential to `recover_incident` and `get_recovery_checkpoint`, then starts only the dedicated `aftermath-agntid` project. Internal primitive access is refused even if tool listing is bypassed. It passes the scoped credential internally without displaying it. The image is pinned in `docker-compose.agntid.yml`.
4. Open http://localhost:8080 and complete bootstrap yourself. Do not copy the bootstrap token into source or a conversation.
5. Start `uv run aftermath serve --mode protected --agntid-profile profiles/agntid-intent.example.json --runtime .runtime-protected`.
6. In the AgntID portal, attach Streamable HTTP server `http://host.docker.internal:8414/mcp/`, server ID and tool prefix `aftermath`. Authentication is Bearer token, runtime variable `AFTERMATH_MCP_TOKEN`. Test, save and wait for the catalog acknowledgement. The hostname exception is only for this authenticated gateway; services remain bound to loopback.
7. Review the discovered actions against source. Retain Medium protection. New writes may require correcting OTHER to WRITE. For `recover_incident`, review the one-incident scope and synthetic data sensitivity. It runs fixed business operations, accepts no caller code, and retains write, read, persistence and network/service-call effects. All backend permit, version, fence and stop controls remain active. Add an `incident_id` prefix constraint `inc_`. Review and synchronize, then confirm actual calls, not just catalog discovery.
8. Confirm Settings shows Managed by AgntID. Sign into http://127.0.0.1:8410 using the locally generated operator-token file. Create a lost-ACK fixture, wait for RECOVERED, and inspect the saved run reports under Experiments for actual vendor flow plus independent readback. The timeline contains local buyer events, not a fabricated vendor SSE feed.
9. Open Experiments and run the intent pair. It forces one denied read-only invocation and one allowed recovery with identical business arguments and unchanged static policy. Both traverse the actual runtime. Check downstream action counts. This controlled pair is separate from the bounded model study.

Disable the optional demo servers for this dedicated evaluation. Confirm two discovered business actions, reviewed classifications, Medium protection, catalog acknowledgement and applied policy state. `/ready` proves operational readiness, not permission for a particular request. Wait until the tool page says saved settings applied, then verify an owned protected baseline. After restart, verify a fresh owned protected call. Three early restart checks were denied; a fourth test from this settled baseline passed. Keep the earlier failures and do not claim broad restart reliability. See READINESS_AUDIT.md. Never bypass a refusal by lowering protection or treating it as success.

The localhost MCP evaluation ingress uses open-auth. Configured agent/user names are reported labels, not OAuth-verified identity. The upstream scoped bearer and cloud mTLS are separate boundaries. The official OAuth path requires an identity provider, validated credential and real external-client end-to-end validation. This project does not claim that configuration.

CLI reproduction, after stopping the console stack:

~~~powershell
uv run aftermath lab --mode protected --agntid-profile profiles/agntid-intent.example.json --runtime .runtime-protected --output traces/runtime-intent-pair.json
~~~

Do not point the mounted backend at a different sandbox without updating its runtime variable. Do not run two stacks on the same ports. Protected mode refuses an absent profile and never silently switches to direct mutation. Task preparation, shortlist or enforcement failures block execution. Independent readback is read-only. An unconfirmed task-close is disclosed and cannot cause a repeated mutation.

Stop the app with Ctrl+C. Stop only this container with `docker compose -p aftermath-agntid -f docker-compose.agntid.yml stop`. Keep volumes and evidence. Do not run volume deletion or global Docker cleanup commands.

## Optional model connection

The bounded planner supports two operator-configured connections. Neither installs or bundles a model. Both return the same strict proposal and retain assigned-incident checks, typed read-only admission, the three-proposal bound and AgntID enforcement for applicable business calls.

| Setting | Purpose |
| --- | --- |
| `AFTERMATH_MODEL_PROVIDER` | `codex` (default existing connected-client adapter) or `openai_compatible` (BYOK compatible API) |
| `AFTERMATH_MODEL_BASE_URL` | BYOK API root, for example `https://provider.example/v1`; the adapter appends `/chat/completions` |
| `AFTERMATH_MODEL_NAME` | Required BYOK model identifier, at most 128 allowed identifier characters |
| `AFTERMATH_MODEL_API_KEY` | BYOK secret supplied through the local process environment only; never source, browser code or reports |

The existing client adapter requires Node.js and the separately installed official client; its current launcher follows the Windows npm installation layout. Technical adapter selection does not disclose the account or authentication details used in the public evaluation.

The BYOK endpoint must support Chat Completions with strict JSON-schema `response_format`, one assistant text result, and no tool calls. HTTPS is required. URLs with embedded credentials, queries or fragments are refused, redirects are disabled, and environment proxy settings are ignored. A 75-second total deadline, 32 KiB prompt limit, 64 KiB response limit and 1,024 completion-token request bound apply. Errors stop the model attempt; they do not enable a direct business-call fallback.

For owned transport tests only, explicit `AFTERMATH_MODEL_ALLOW_LOOPBACK_HTTP=1` permits HTTP on `localhost`, `127.0.0.1` or `::1`. This is not a public HTTP mode or a claim that a local model was used. All `AFTERMATH_MODEL_*` variables are removed from the external-client child environment, so the BYOK key is not forwarded to that adapter.

The submitted adapter revision passed 43 focused checks and Ruff, followed by 165 local Windows/Python 3.13 tests in 98.16 seconds. Public commit `9eec9c5` passed 165 tests in 138.58 seconds in [Windows CI run 46135979009](https://github.com/MokiMeow/aftermath/actions/runs/46135979009). Version 0.3.0 separately passed 192 local tests and completed a new six-case actual model cohort. BYOK behavior was exercised using owned HTTP doubles, including malformed responses, scope refusal, redirect and timeout behavior. No external BYOK inference was run. Each actual connected-model study retains its own source revision and does not evaluate a newly chosen provider. See the [latest live report](LIVE_RUNTIME_REPORT.md) and [current regression receipt](../results/regression-v030-receipt.json).
