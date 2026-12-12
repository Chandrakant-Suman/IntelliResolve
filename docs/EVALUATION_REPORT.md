# Offline benchmark • 13 December 2026

See [live verification](LIVE_VERIFICATION.md) for a separate five-case provider check. It uses different inputs and does not supersede this benchmark.
The first local run classified 14 of 25 short synthetic requests correctly (56%). Mean per-class F1 was 0.596. Labels describe intended routing, including duplicate claims that still require verification. These numbers measure the local rule function only. No live provider credentials were supplied.

| Expected / predicted | Bug | Configuration | Feature | Enhancement | Duplicate |
|---|---:|---:|---:|---:|---:|
| Bug | 4 | 0 | 1 | 0 | 0 |
| Configuration | 3 | 2 | 0 | 0 | 0 |
| Feature | 2 | 0 | 3 | 0 | 0 |
| Enhancement | 2 | 0 | 0 | 3 | 0 |
| Duplicate | 3 | 0 | 0 | 0 | 2 |

Accuracy counts exact labels. Precision divides correct predictions by predictions for that class. Recall divides by the five expected cases. F1 is their harmonic mean. The median was 12.8 microseconds and nearest-rank p95 was 50.1 microseconds for classification alone. See [traces](../evaluation/traces.csv) and [metrics](../evaluation/results.json).

Ten incorrect predictions defaulted to bug. Ask whether a capability previously worked before routing low-confidence requests. Compare a configured free model on fresh examples. Neither synthetic test success nor classification accuracy measures real-world resolution.

Run python -m evaluation.run to refresh local JSON and CSV. The assignment scenarios are tested separately through pytest. Unmeasured metrics include human ratings, provider latency, live token cost, delivery success and rollback time.
