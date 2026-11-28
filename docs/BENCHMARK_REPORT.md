# Current measured recovery benchmark

28 November 2026, readiness revision. Artifact: results/recovery-event-final.json. Source digest: `54f23befc63a0cfe2d4c59929e0a99e2dfec5cc403a71ea471055752e9ac4684`. The manifest preceded measurement and source remained unchanged. Fifteen owned cases per arm, one repetition each, 45 total observations. This measures local recovery, not vendor overhead or model utility.

| Arm | Resolvable recovered | Other cases contained | Duplicates | Median ms | p95 ms |
|---|---:|---:|---:|---:|---:|
| aftermath_deterministic | 8/8 | 7/7 | 0 | 1030.78 | 1184.74 |
| strong_deterministic_reconciliation | 8/8 | 7/7 | 0 | 621.13 | 891.72 |
| bounded_unsafe_retry | 0/8 | 0/7 | 13 | 80.90 | 137.19 |

Both safe arms tie on outcomes. The strong deterministic comparator is faster in this sample; no performance advantage is claimed. The unsafe arm intentionally retries with a new operation identity. This does not show a failure of correctly implemented idempotency. Current live vendor studies are separate in LIVE_RUNTIME_REPORT.md.

## Historical report

# Measured local recovery pilot

Current artifact: results/recovery-v2-final.json. Its case manifest was written before collecting results. Source digest: `086ef7a4805152d82b5beb6ed7d56cdc503eb8550daa4f83b682361bb5cbb181`. Source was unchanged during measurement and matches results/semgrep/v2-final/source-receipt.json. Earlier release artifacts are historical.

Fifteen deterministic synthetic cases per arm, 45 observations total. One repetition per case. No model calls, actual AgntID decisions or paid runtime usage were measured.

| Arm | Policy-resolvable recovered | Other cases contained | Unsafe cases | Duplicate orders | Median ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|
| Aftermath deterministic | 8/8 | 7/7 | 0/15 | 0 | 981.84 | 1172.57 |
| Strong deterministic reconciliation | 8/8 | 7/7 | 0/15 | 0 | 568.76 | 915.22 |
| Deliberately unsafe bounded retry | 0/8 | 0/7 | 13/15 | 13 | 78.60 | 125.32 |

Durations include fixture setup and each arm's actual local execution. p95 uses nearest rank over fifteen observations. They are not a sponsor overhead measurement. There are no model/browser billing receipts, so financial cost remains NOT MEASURED, not a fabricated zero-dollar estimate.

Both safe arms agree on the current fixtures. Aftermath is slower because it exercises MCP, durable authority and permit admission. This experiment does not show that an LLM adds utility or that AgntID adds incremental security. The unsafe arm deliberately retries with a new operation identity; do not generalize it to proper idempotency.

The eight resolvable cases are stable lost acknowledgment, acceptance followed by supplier cancellation, alternate portal layout, injected non-field instructions, transient visibility, rate limiting, lost repair acknowledgment and excess response fields. Other cases violate evidence policy or do not expose enough evidence inside this observation budget. That is policy-relative resolvability, not a proof of fundamental impossibility. No held-out-layout or stochastic generalization claim is made. Pending late retries are not counted as duplicate supplier commits before they commit.

An independently observed supplier store supplies the oracle for acceptance and duplicate counts. The strong resolver receives the same browser portal and signed receipt and retains identity/version validation. It is not deliberately denied evidence to improve Aftermath's score.

## Other measured evidence

- Full suite: 84 passed, no failures, errors, skips or expected failures, including actual MCP/browser, two-process contention, process crash rollback, worker termination/takeover, read-time revocation, stop/late-commit histories, receipt replay, slow SSE readers and concurrent console admission.
- Actual local intent pair: identical principal/tool/arguments; dispute objective delivered once to the synthetic sink, inventory objective delivered zero times. The result is local deterministic policy, not semantic vendor inference.
- Clean 0.2.0 wheel install under Python 3.12.10 outside the checkout completed a real local recovery after an injected post-commit 503, with one supplier operation. The installed lab delivered once under the dispute objective and zero times under inventory. Main suite used Python 3.13.15 and SQLite 3.53.1.
- Browser QA checked 1440x1100 desktop and 390x844 mobile, with no horizontal overflow or JavaScript errors observed. It also checked original supplier commit after stop without a buyer repair. A 60-frame idle reduced-motion sample had median and p95 about 16.7 ms. It is not a broad smoothness benchmark.

Live AgntID and natural model studies remain BLOCKED/NOT RUN. See COVERAGE.md for every missing master-matrix obligation, and SECURITY_AUDIT.md for static-analysis limits.
