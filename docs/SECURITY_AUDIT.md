# Current review, 28 November 2026

Application digest: `54f23befc63a0cfe2d4c59929e0a99e2dfec5cc403a71ea471055752e9ac4684`. All 121 regression tests pass, with zero errors, failures or skips. Ruff passes. The eight approved Semgrep CE 1.187.0 packs ran sequentially with telemetry off: zero findings, zero failed or skipped scans. elttam remains partial with 12 rule parse errors; other packs have zero reported rule errors. Pro is unavailable, so no cross-file Pro analysis is claimed. Exact source, rules and result receipts are under results/semgrep/event-final. Zero findings is not certification.

Current improvements reject unexpected client proposal fields and reserved context, preserve denial/error/review provenance, and scope the installed upstream credential to two business tools instead of ten. Forced primitive calls with that credential fail at the actual local MCP boundary. Actual configured extra-argument tests produce zero repair. These are application controls, not vendor denials.

The fresh live study matched 16 of 16 fixed outcomes. A controlled outage and restart passes after saved protection settings applied, with three earlier failures retained. Open-auth loopback ingress still does not authenticate reported client identity. Natural model-agent runs, vendor audit import and hostile OS isolation remain absent. Full evidence and limits are in READINESS_AUDIT.md and LIVE_RUNTIME_REPORT.md.

The unchanged external dependency audit reports zero known audited vulnerabilities; the local editable distribution is skipped. No audit suppression was added.

## Historical review

# Local security review record

25 November 2026. This is a prototype review, not a security certification.

## Dependency audit

The first pip-audit run reported 11 advisory records against MCP 1.26.0, with some repeated advisory IDs. That version was removed. The official MCP 1.30.0 maintenance release documents the relevant changes: https://github.com/modelcontextprotocol/python-sdk/releases/tag/v1.30.0 .

The final installed-environment audit reports no known vulnerabilities in audited external packages. The local editable project itself is not an advisory-database package and is skipped. Artifacts: results/dependency-audit-before.json and results/dependency-audit.json. No suppressions or vulnerability ignores were added.

## Semgrep

The owner approved the exact plan recorded in results/semgrep/APPROVAL.md and rulesets.json. Semgrep CE 1.187.0 ran the skill's unmodified scan runner, one ruleset process at a time, with metrics off. Pro was unavailable and no login or license purchase was performed.

The final run produced eight scan records and merged SARIF, with zero findings, zero failed scans, zero skipped scans and no oversized/covered-nothing entries. The application source digest was unchanged across the final scan.

The current snapshot is under results/semgrep/v2-final and matches results/recovery-v2-final.json, source digest `086ef7a4805152d82b5beb6ed7d56cdc503eb8550daa4f83b682361bb5cbb181`. The original handoff and third-party font license retain their original bytes; local whitespace checks exclude those preserved source documents.

| Ruleset | Files opened | Limitation |
|---|---|---|
| p/secrets | 21 | Pattern coverage only |
| p/security-audit | 21 | CE analysis |
| Trail of Bits | 21 | CE analysis |
| elttam | 21 | Partial: 12 Java rule parse errors |
| Apiiro | 15 | Partial: 3 rule parse errors, including one JavaScript/TypeScript obfuscation rule |
| p/javascript | 1 | CE analysis |
| p/fastapi | 14 | CE analysis |
| p/python | 14 | CE analysis |

The first run's secrets pack opened no files; that incomplete output is archived under results/semgrep/initial. The current rerun covered 21 files in that pack. This correction does not remove the two partial-rule limitations. Rulesets contained some non-rule YAML and a join-mode file pruned by the skill's documented runner; those pruning counts were reported by the tool. No application file or failing assertion was removed to improve the result. The runner labels the two parse-error outputs partial despite reporting no failed scan processes; these are not eight fully clean rule packs.

No cross-file Pro taint analysis, external independent reviewer, live AgntID test or production penetration test was performed. Zero static findings is not proof that the implementation is vulnerability-free. Test and runtime credential folders were outside this source scan target.

Cleanup limitation: automatic approval review rejected deletion of the generated rule clones, with only 'blocked by policy' as its stated reason. No deletion was executed or retried through another mechanism. The clones remain under the ignored results/semgrep/repos directory. Their revisions are recorded in rule-revisions.json; they are not application code or dependencies.

## Design review and deterministic checks

The sharp-edges review identified risks from cross-database permit consumption, stale worker authority, stop races, implicit mode downgrade, and sequence allocation before commit. The implementation co-locates buyer authority and effects, rejects old fences/versions/epochs, refuses protected startup, and serializes event sequence allocation with the buyer write transaction.

Tests cover actual MCP authentication, strict arguments, raw-service credential rejection, forged and misbound evidence, stored evidence tampering, deadline/revocation/version changes, single-use replay, two-process contention, real process exit mid-transaction, stop histories, receipt replay, console origin/session/host/body controls, and persisted SSE resume. Coverage gaps remain listed in docs/COVERAGE.md.

The 0.2.0 suite has 84 passing tests with no skips. Additional checks cover distinct permits racing for one effect, post-commit HTTP failure reconciliation, actual worker termination and fenced takeover, revocation during a real blocked read, late original commit after local stop, durable migration, malformed/weak configuration, separate lab control and execution identities, concurrent login/queue limits, revoked open SSE streams, cursor gaps and slow readers. Child processes receive an allowlisted environment rather than inheriting unrelated provider/service credentials. A response is never called DENY merely because a service is unavailable.

Ruff security rules and JavaScript syntax checking also run. A separate token-pattern check over publishable files supplements the scan; runtime secrets are never intentionally read or scanned into public artifacts.

Remaining material deployment limits: shared OS user, plaintext loopback transport, local HTTP cookie, single-tenant fixture identity, fixture controller powerful by design, no production retry scheduler, no remote atomicity protocol, no natural model experiments, no verified vendor integration.
