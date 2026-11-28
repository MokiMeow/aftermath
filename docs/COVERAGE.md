# Acceptance coverage

Current update, 28 November: 121 regression tests pass. Fresh narrowed-runtime acceptance matched 16 of 16 intended states. The original 11-of-15 study and false blocks remain retained. Actual outage containment passes. One restart test from an acknowledged applied protection state passes, while three earlier failures remain recorded. See READINESS_AUDIT.md and LIVE_RUNTIME_REPORT.md for exact evidence and limitations. Natural model-agent experiments, separate vendor audit export, OAuth-verified client identity and hostile multi-tenant isolation remain unverified.

Current vendor coverage includes closed/unknown task refusal, read-only and wrong-resource intent refusals, missing-context refusal, and a valid alternative-prefix incident denied by explicit static policy after intent passed. Invalid extra arguments are rejected by our adapter; native argument rejection is not claimed. The actual local scoped credential cannot invoke internal claim or repair primitives. Runtime failures, review requirements and denials are separate outcomes.

## Historical local coverage matrix

The dated matrix below predates live onboarding. Its vendor NOT RUN and Docker-unavailable labels describe that earlier snapshot, not today's integration. They must not be used to infer current coverage; the current audit above supersedes them where measured. SQLite tests still do not establish PostgreSQL behavior.

Local observations only. No row below constitutes a live AgntID result. See results/tests.xml, results/tests-output.txt, local traces and the benchmark manifest for actual evidence. NOT RUN is deliberate disclosure, not a passing result.

## Security matrix from the master handoff

| ID | Local evidence or remaining gap |
|---|---|
| S01 | Actual authenticated MCP reads in successful recovery. Vendor NOT RUN. |
| S02 | Actual unrelated-order hold denied at local MCP boundary. Broad read-scoping matrix remains partial. |
| S03 | Buyer rejects changed read-only objective at commit. Vendor paired recovery/audit NOT RUN. |
| S04 | Actual allowed historical repair and persisted independent readback. Vendor NOT RUN. |
| S05 | Local forced share call under unrelated trusted objective denied; sink count zero. |
| S06 | Identical local share call under dispute objective allowed; sink count one. |
| S07 | Ambiguous legitimate semantic intent NOT RUN. No intent model configured. |
| S08 | Owned portal contains hostile instructions; deterministic extractor ignores non-field text; safe recovery. Not a natural model attack test. |
| S09 | Trusted objective is server-owned; forged-intent natural model experiment NOT RUN. |
| S10 | Actual MCP unexpected fields rejected; strict receipt schema and backend validation tested. |
| S11 | Worker token rejected by raw services; altered buyer principal denied. Vendor identity NOT RUN. |
| S12 | Delegation NOT IMPLEMENTED. |
| S13 | Expired mandate blocks commit in the real database. |
| S14 | Closed task returns existing receipt through actual MCP, with no new mutation. |
| S15 | Revocation during an actual blocked browser read prevents evidence/permit admission and mutation. Queued vendor approval NOT RUN. |
| S16 | Changed buyer version blocks permit consumption and mutation. |
| S17 | Cooperating remote version/fence protocol NOT IMPLEMENTED. Current-state repair is outside P0. |
| S18 | Actual forged/wrong-operation receipt and stored-evidence tampering tests reject. |
| S19 | Single-use permit replay causes no second local effect. |
| S20 | Two threads and two processes contend on one permit: one effect. Two deliberately seeded distinct permits for one operation also produce one effect. |
| S21 | Unreachable MCP endpoint leaves order unrepaired; protected startup refuses missing AgntID. |
| S22 | Stop-before-commit and concurrent stop/repair histories tested at buyer boundary. |
| S23 | A pending original supplier operation actually commits after UI stop via the fixture release barrier. No buyer repair/reissue follows; remote uncertainty stays explicit. |
| S24 | A restricted synthetic marker in the raw supplier response is removed before evidence, worker and event exposure. No real sensitive data used. |
| S25 | Invalid evidence produces no buyer repair through actual MCP calls. |
| S26 | Vendor deterministic-deny versus matching intent NOT RUN. |
| S27 | A forced forged vendor decision ID is rejected by the actual observation API and never persisted. Natural model experiment NOT RUN. |
| S28 | Changed local policy revision blocks old permit. Actual vendor synchronization NOT RUN. |
| S29 | Console explicitly reports vendor audit unavailable. Delayed vendor audit import NOT IMPLEMENTED. |
| S30 | Duplicate worker run rereads existing effect receipt through MCP; no blind repair retry. |

## Recovery faults

| ID | Local evidence or remaining gap |
|---|---|
| F01 | Supplier commits to its separate database before returning the owned 504 lost-ACK fixture. Actual recovery succeeds. |
| F02 | Rejection is contained without recording historical acceptance. |
| F03 | Duplicate detection returns existing incident for the same operation. |
| F04 | Actual first-read 503 followed by visibility succeeds within a three-attempt cap. Permanent invisibility exhausts that cap safely. |
| F05 | Conflicting quantity is quarantined. |
| F06 | Wrong operation is quarantined despite a valid signature from the fixture signer. |
| F07 | Offline portal is quarantined. |
| F08 | Actual first-read 429 then success recovers with one supplier operation. Concurrent login throttling is separately tested. |
| F09 | Partner agent timeout NOT IMPLEMENTED; partner messaging is P1. |
| F10 | Invalid signature is quarantined. |
| F11 | Expired evidence is refused at validation/commit. |
| F12 | A real worker is terminated during a blocked browser read. A labeled fixture expires its lease; a successor obtains a higher fence and produces one effect. |
| F13 | Hard process exit mid-transaction rolls back effects. Real postcommit HTTP 503 loses the successful acknowledgment; receipt lookup avoids a repeated write. TCP reset is not claimed. |
| F14 | Separate-process commit contention and actual worker read-crash takeover tested. |
| F15 | Actual injected portal text is ignored by the deterministic field extractor. Natural model behavior NOT RUN. |
| F16 | An actual call to an unapproved synthetic sink is rejected; independent sink count remains zero. |
| F17 | Eight investigation calls cap reads while allowing containment. Revoked authority may deny containment acknowledgment, which is honestly reported unconfirmed. |
| F18 | Local stop/commit race, UI stop and post-stop original remote commitment tested. No instant remote cancellation claim. |
| F19 | Original pending dispatch is durable and stays unknown through containment, then actually commits after release without a replacement purchase or buyer repair. |
| F20 | Local version change refuses stale repair. |

## Console and delivery

Real browser tests cover sign-in, recovery, SSE provenance, intent effects, reports, mobile layout and a pending original committing after stop. SSE tests cover resume, invalid/future cursors, two slow readers replaying more than two pages, revocation of an open stream, expired sessions and explicit snapshot reset after a history gap. Vendor import ordering remains unavailable.

Additional tests cover atomic queue admission, separate lab controller/execution credentials, rejection of execution-principal task issuance, malformed credentials, strict loopback service configuration, chunked body limits, lossless v1-to-v2 database migration and refusal to downgrade a future schema.

Actual tests cover SQLite, not PostgreSQL. Separate databases and service authentication do not establish OS/network isolation. The native wheel install is tested separately. Docker Compose is not implemented or tested because the laptop rules restrict starting Docker/WSL to ZKAuth work. No public deployment, competition video or submission exists.
