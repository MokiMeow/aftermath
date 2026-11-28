# Safety and operating boundaries

Aftermath separates task authorization, business admission and effect verification. The hosted demo and the authenticated execution runtime are separate surfaces.

## Public demo

The public entry replays recorded synthetic incidents in the browser. It requires no operator token and has no connection to the owner's executor, signing keys, AgntID bootstrap credential or model connection. Scenario choices affect only demo state. Recorded decisions must remain labeled as replay, with no claim that opening the page runs a new vendor decision.

Deploy only the exported public demo as a public static site. Do not expose the protected localhost services or remove operator authentication to make a demo accessible.

## Authenticated execution runtime

The real runtime binds separate services to loopback and uses distinct generated credentials. Operator access uses an HttpOnly SameSite=Strict one-hour session, exact-origin mutation checks, login throttling, trusted-host checks, body limits and security headers. The local HTTP cookie is intentionally not marked Secure; a production deployment needs its own TLS and identity design.

Protected mode requires an explicit AgntID profile and refuses an absent route. Required task preparation, intent or policy failure prevents direct repair. The trusted orchestrator can separately hold retries and contain uncertainty. A projected result or runtime health check never proves that an action was authorized or that its effect occurred.

The installed upstream credential exposes only the bounded recovery workflow and checkpoint read. Direct internal claim or repair calls with that credential are refused. Raw buyer, supplier and warehouse endpoints require their own credentials. These are application service boundaries; the controlled local runtime is not an OS sandbox against an attacker with the laptop user's filesystem access.

The evaluation AgntID ingress uses loopback open-auth. Configured client names are reported labels rather than OAuth-verified user claims. Upstream bearer authentication and cloud mTLS are separate boundaries. An internet-facing multi-user executor needs verified client identity, tenant isolation and deployment-specific controls.

## Commit-time admission

The buyer checks current tenant, principal, mandate, objective, phase, policy revision, stop epoch, lease ownership and fence, evidence signature and digest, exact operation and order, expected buyer version and an unused unexpired permit.

The local transaction applies the acknowledgment fact, consumes the permit, creates the effect receipt and appends the event together. Effect uniqueness prevents two permits from creating a second local repair. No database lock is held during browser or model work.

Stop and repair share the authoritative admission boundary. A repair committed before stop remains committed; one admitted after the changed epoch is refused. Previously dispatched remote work can still complete and remains explicitly uncertain until evidence establishes its outcome.

This protocol repairs historical acknowledgment. It does not establish current supplier fulfillment or distributed exactly-once execution across independent organizations.

## Model and evidence handling

The bounded model planner supports an existing installed-client connection and an optional BYOK compatible API. Both return strict typed proposals for one assigned incident, with local objective admission and the same AgntID business route. The installed-client path disables shell and external tools and does not inherit model-key configuration. The BYOK path requires bounded HTTPS without redirects and keeps its key in the local process. Business credentials are not sent to either model connection. BYOK protocol tests use owned HTTP doubles; live external inference is not claimed. No model is bundled, and the public demo never invokes these adapters.

Supplier text, model output and projected tool explanations are untrusted data. They are never rendered as HTML or treated as permit authority. Actual vendor observations, local checks, execution responses and independent verification stay distinct.

## Publication hygiene

Keep `.runtime*/`, `.env*`, keys, tokens, signing material, runtime databases, private logs and dependency caches outside Git and release archives. Keep raw licensed music private with its license receipt. Public evidence uses synthetic records and preserves failures, source revisions and exact reproduction commands.

See docs/THREAT_MODEL.md, docs/SECURITY_AUDIT.md and the measured study records for the checks exercised on each revision.
