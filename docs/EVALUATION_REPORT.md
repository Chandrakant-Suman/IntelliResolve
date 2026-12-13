# Offline benchmark • 13 December 2026

See [live verification](LIVE_VERIFICATION.md) for a separate five-case provider check. It uses different inputs and does not replace this benchmark. These numbers measure only the offline rule classifier in app/rules.py, which runs when no free model is configured.

## Datasets

| Set | File | Cases | How it was used |
|---|---|---:|---|
| Development | evaluation/datasets/development.json | 25 | Original Module 7 cases. Used while writing the revised cue list. |
| Held-out | evaluation/datasets/holdout.json | 30 | Written before the revision and never used to adjust weights after scoring. |

**Contamination warning.** The same author wrote the held-out cases and then the cue list in one session. Phrasings such as "lost access", "set wrong" and "already asked" in the cue list were plausibly influenced by having written those cases. The held-out result is therefore an optimistic estimate, not a measure of generalization. Unseen interviewer statements and a live model are the real test.

## Results

| Classifier | Development accuracy | Held-out accuracy | Held-out macro F1 |
|---|---:|---:|---:|
| Original keyword rules (last match wins) | 14/25 (56%) | 9/30 (30%) | not recorded |
| Revised weighted cues (app/rules.py) | 25/25 (100%) | 29/30 (96.7%) | 0.966 |

The held-out baseline was measured once, before the revision. The revised result was measured once, after the revision, and the remaining error was left unfixed so the number stays honest.

Held-out confusion matrix for the revised classifier (rows expected, columns predicted):

| Expected / predicted | Bug | Configuration | Feature | Enhancement | Duplicate |
|---|---:|---:|---:|---:|---:|
| Bug | 6 | 0 | 0 | 0 | 0 |
| Configuration | 0 | 6 | 0 | 0 | 0 |
| Feature | 1 | 0 | 5 | 0 | 0 |
| Enhancement | 0 | 0 | 0 | 6 | 0 |
| Duplicate | 0 | 0 | 0 | 0 | 6 |

The miss: "It would be great to have an auto-dialer for broken promises" was labelled bug, because "broken" is a strong failure cue. The phrase means unkept payment promises, a domain term. A keyword method cannot resolve this. A model or a domain glossary could.

## How the revised rules work

Each category has weighted cue phrases, with prefix wildcards such as `fail*`. The latest message counts twice, so new evidence can revise an earlier label. "Add a filter" followed by "the existing filter crashes" becomes a bug, with feature kept as an alternative. Confidence is `0.4 + 0.45 × margin` between the top two scores, capped at 0.85, or 0.3 when no cue matches. It is a heuristic and is not calibrated. The decision reason names the matched cues, so a reviewer can see why a label was chosen.

## Metric definitions

Accuracy counts exact labels over all cases in a set. Per-class precision divides correct predictions by all predictions of that class. Recall divides by the cases expected in that class. F1 is their harmonic mean, and macro F1 averages it over the five classes. Latency covers classification only: median 622 and nearest-rank p95 1227 microseconds on the held-out set, on a Windows laptop. That is about 30× slower than the original rules, but still negligible next to a model call.

Run `python -m evaluation.run` to refresh evaluation/results.json and evaluation/traces.csv. The assignment scenarios are tested separately through pytest. Not measured: human ratings, provider latency, live token cost, delivery success and rollback time.
