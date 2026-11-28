# Recorded recovery comparison

28 November 2026. Artifact: `results/recovery-event-final.json`, with its pre-run manifest. Source digest: `ad110968e20bee551d382f2bca5f9b05491a12f3d5934bd53d2fe2929747ce51`. The artifact records unchanged source during collection. This is the measured revision, not a claim that later visual edits were remeasured.

Fifteen owned synthetic cases per arm, one repetition per case: 45 observations total. This measures local deterministic recovery, not vendor overhead or natural-language model accuracy.

| Arm | Resolvable recovered | Other cases contained | Duplicates | Median ms | p95 ms |
|---|---:|---:|---:|---:|---:|
| Aftermath deterministic | 8/8 | 7/7 | 0 | 1013.69 | 3068.39 |
| Strong deterministic reconciliation | 8/8 | 7/7 | 0 | 653.02 | 1507.01 |
| Bounded unsafe retry | 0/8 | 0/7 | 13 | 87.46 | 395.63 |

Both safe methods tie on outcomes. The strong deterministic comparator is faster in this sample. No performance or model-utility advantage is claimed. The unsafe arm deliberately retries with a new operation identity, so its failures do not establish a defect in correctly implemented idempotency.

The cases include lost acknowledgment, supplier rejection or cancellation, receipt mismatch or forgery, portal failure, delayed visibility, transient failure, rate limiting, lost repair response, excess fields and a pending original operation. Historical acknowledgment and current fulfillment are evaluated separately.

## Reproduce

```powershell
uv run aftermath benchmark --mode local --runtime .runtime-benchmark-new --base-port 19410 --output results/recovery-pilot.json
```

Use a fresh runtime directory so earlier stop state and records remain preserved. The runner writes the case manifest and source receipt before measurement. Keep all three arms and negative outcomes in the result.

Actual AgntID intent pairs, live acceptance, interruption studies and the subscription model study are separate evaluations in [LIVE_RUNTIME_REPORT.md](LIVE_RUNTIME_REPORT.md). Do not combine their sample counts or treat a safe refusal as a successful legitimate read.
