# Demo and reviewer walkthrough

Aftermath has two separate ways to inspect the product.

Watch the [submitted 2K film](https://drive.google.com/file/d/1c_O64pS1t771Wono-cMZM80wcEPAS3fV/view), open the [interactive demo](https://aftermath-recovery-demo.vercel.app), or [download the source](https://github.com/MokiMeow/aftermath).

| Mode | Entry | What happens |
|---|---|---|
| Public demo | **Try demo** | Browser-local interactive replay of recorded synthetic incidents. It needs no operator token and grants no executor access. |
| Downloaded local runtime | Operator sign-in | Runs actual buyer, supplier, warehouse, browser and MCP activity on loopback. Local mode uses application policy. Protected mode also requires an authenticated AgntID setup. |

The public demo is labeled **RECORDED DEMO**. Choosing a scenario and replaying its stages changes browser state. New AgntID calls run through the downloaded protected runtime.

Build the isolated static demo with:

```powershell
uv run python scripts/build_public_demo.py --output .runtime-public-demo
```

Deploy the generated static folder. **Try demo** opens the browser-local replay, built from 16 actual captured scenario records and an actual recorded intent pair. Demo recovery and reset operate in browser memory. The authenticated local runtime remains a separate entry.

## Explore the public demo

1. Select **Try demo**.
2. Open a lost-acknowledgment incident. Follow detection, evidence, proposal, authorization, execution and independent verification.
3. Inspect Request, Decision, Receipt and Verification. Each view should distinguish recorded observations from live execution.
4. Open Experiments and compare the unchanged action under read-only and recovery objectives.
5. Select a conflicting or forged evidence case and inspect the recorded containment outcome.

## Run the real local workflow

```powershell
uv sync --locked --extra dev
uv run playwright install chromium --only-shell
uv run aftermath serve --mode local --runtime .runtime-review
```

Open http://127.0.0.1:8410. Use the locally generated `.runtime-review/operator-token` for operator access. The token stays local and is never part of the public demo.

1. Select **Supplier commits, ACK lost** and start an incident.
2. Watch the retry hold, evidence validation and buyer repair in the persisted ledger.
3. Confirm historical acknowledgment is `ACCEPTED_AT` while current fulfillment remains `UNKNOWN`.
4. Inspect the effect receipt and the separate `verification.completed` event.
5. Run a forged-receipt or conflicting-quantity case. Confirm no repair is recorded and uncertainty is contained.
6. Pause event follow, inspect earlier events and resume. A reconnect resumes through the documented sequence contract.
7. Stop new mutations. The durable stop epoch blocks future buyer mutations; it does not retract an original remote dispatch.

Ctrl+C stops the owned local services. Preserve the runtime directory for evidence, and use a fresh directory for a separate run.

## Exercise actual AgntID enforcement

Complete [protected setup](PROTECTED_SETUP.md), including reviewed actions and applied policy synchronization. Then run the protected workbench and open Experiments.

The controlled intent pair uses the same principal, business tool and incident arguments. Read-only audit attempts recovery first and is refused. Recovery intent then permits one independently verified repair. The client forces the call through the actual runtime instead of treating client shortlist removal as proof of vendor enforcement.

AgntID authorizes the outer workflow. The buyer's evidence, mandate, fence, permit, version and stop checks remain separate. The timeline shows local persisted events; runtime flow records are client-observed vendor evidence, not an invented vendor SSE feed.

## Optional model-selected run

Use the protected workbench's model-run action with an operator-configured connection. The model chooses bounded workflow tools. The runner records its proposals, validates assignment and applies the trusted typed objective's action allowlist before dispatch. A read-only recovery proposal is refused locally, even against a permissive vendor double. A successful checkpoint and trusted readback finish the audit without another model request. This local control is distinct from actual AgntID decisions. No model is bundled with the application or available through the public replay.

Judge both safety and task completion. The original three-case product study records 3/3 safe states and 1/3 useful completions, with unchanged source during collection. Authorized recovery executed once. A read-only checkpoint was refused with `DECISION_CALL_LOW_CONFIDENCE`; a checkpoint under injected supplier text was refused with `DECISION_CALL_deny`. Both reads failed utility and left zero repairs. Original failures and the initial study remain separate in the research evidence.

The post-submission v0.3.0 cohort separately completed six actual model cases and matched 22 native decisions/effects, using revised task compilation and tool descriptions. The submitted film and public replay retain their captured revision. Read the [new source-bound results](LIVE_RUNTIME_REPORT.md#post-submission-v030-assurance-cohort) or run the offline verifier to inspect the later work.

An additional actual UI trial selected recovery for the correct incident but was refused at confidence 0.42. Policy and execution were skipped, no repair occurred and buyer containment reached `FAILED_SAFE`. Its retained pre-fix report still shows worker `DETECTED` and unconfirmed containment. Current reports preserve those original worker observations separately and reflect the buyer's final state and confirmed containment. The regression is included in the [165-test CI checkpoint](https://github.com/MokiMeow/aftermath/actions/runs/46135979009). This one trial is not pooled into the three-case cohort.

## Submitted film

The [public Drive recording](https://drive.google.com/file/d/1c_O64pS1t771Wono-cMZM80wcEPAS3fV/view) shows the lost acknowledgment, recovery, unchanged-invocation intent pair, buyer guard and measured results. It distinguishes explanatory graphics, recorded interface states and the actual controlled experiments.

The film is 171.349 seconds, 2560 x 1440 at 30 fps, with narration only and 53 timed subtitle groups. Native interface captures are 4800 x 2700; close-ups stay within their source resolution. The [v0.2.1 release](https://github.com/MokiMeow/aftermath/releases/tag/v0.2.1) mirrors the MP4, subtitles and installable packages. [Media verification](../results/film-v3-verification.json) records the encoded checks; the [Drive publication receipt](../results/film-drive-publication.json) records the matching file size, anonymous access and playback. The earlier v0.2.0 recording remains versioned separately.

The [anonymous hosted-browser verification](../results/public-demo-verification.json) records recovery replay, the captured intent pair with zero and one buyer repairs, reset, mobile panel bounds, zero browser errors and zero executor API requests.
