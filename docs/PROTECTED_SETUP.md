# Protected setup

The local-only path in README needs no vendor account. This path requires Docker Desktop, an AgntID account, organizer-enabled managed intent, and an authorized bootstrap. No local model or personal inference key is required. ChatGPT subscription access is not used as an API credential.

1. Run `uv sync --locked --extra dev` and `uv run playwright install chromium --only-shell`.
2. Initialize an owned sandbox: `uv run aftermath init --runtime .runtime-protected`.
3. Start Docker Desktop. Run `uv run python scripts/prepare_agntid.py --runtime .runtime-protected` before starting the app services. This narrows the installed backend credential to `recover_incident` and `get_recovery_checkpoint`, then starts only the dedicated `aftermath-agntid` project. Internal primitive access is refused even if tool listing is bypassed. It passes the scoped credential internally without displaying it. The image is pinned in `docker-compose.agntid.yml`.
4. Open http://localhost:8080 and complete bootstrap yourself. Do not copy the bootstrap token into source or a conversation.
5. Start `uv run aftermath serve --mode protected --agntid-profile profiles/agntid-intent.example.json --runtime .runtime-protected`.
6. In the AgntID portal, attach Streamable HTTP server `http://host.docker.internal:8414/mcp/`, server ID and tool prefix `aftermath`. Authentication is Bearer token, runtime variable `AFTERMATH_MCP_TOKEN`. Test, save and wait for the catalog acknowledgement. The hostname exception is only for this authenticated gateway; services remain bound to loopback.
7. Review the discovered actions against source. Retain Medium protection. New writes may require correcting OTHER to WRITE. For `recover_incident`, review the one-incident scope and synthetic data sensitivity. It runs fixed business operations, accepts no caller code, and retains write, read, persistence and network/service-call effects. All backend permit, version, fence and stop controls remain active. Add an `incident_id` prefix constraint `inc_`. Review and synchronize, then confirm actual calls, not just catalog discovery.
8. Confirm Settings shows Managed by AgntID. Sign into http://127.0.0.1:8410 using the locally generated operator-token file. Create a lost-ACK fixture, wait for RECOVERED, and inspect the saved run reports under Experiments for actual vendor flow plus independent readback. The timeline contains local buyer events, not a fabricated vendor SSE feed.
9. Open Experiments and run the intent pair. It forces one denied read-only invocation and one allowed recovery with identical business arguments and unchanged static policy. Both traverse the actual runtime. Check downstream action counts. This controlled pair is separate from the optional subscription model study.

Disable the optional demo servers for this dedicated evaluation. Confirm two discovered business actions, reviewed classifications, Medium protection, catalog acknowledgement and applied policy state. `/ready` proves operational readiness, not permission for a particular request. Wait until the tool page says saved settings applied, then verify an owned protected baseline. After restart, verify a fresh owned protected call. Three early restart checks were denied; a fourth test from this settled baseline passed. Keep the earlier failures and do not claim broad restart reliability. See READINESS_AUDIT.md. Never bypass a refusal by lowering protection or treating it as success.

The localhost MCP evaluation ingress uses open-auth. Configured agent/user names are reported labels, not OAuth-verified identity. The upstream scoped bearer and cloud mTLS are separate boundaries. The official OAuth path requires an identity provider, validated credential and real external-client end-to-end validation. This project does not claim that configuration.

CLI reproduction, after stopping the console stack:

~~~powershell
uv run aftermath lab --mode protected --agntid-profile profiles/agntid-intent.example.json --runtime .runtime-protected --output traces/runtime-intent-pair.json
~~~

Do not point the mounted backend at a different sandbox without updating its runtime variable. Do not run two stacks on the same ports. Protected mode refuses an absent profile and never silently switches to direct mutation. Task preparation, shortlist or enforcement failures block execution. Independent readback is read-only. An unconfirmed task-close is disclosed and cannot cause a repeated mutation.

Stop the app with Ctrl+C. Stop only this container with `docker compose -p aftermath-agntid -f docker-compose.agntid.yml stop`. Keep volumes and evidence. Do not run volume deletion or global Docker cleanup commands.
