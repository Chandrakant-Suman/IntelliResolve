# Live integration verification • 13 December 2026

The checks used synthetic requests. The application runs locally with Atlas M0 for persistence. The evaluation used isolated case storage and charged each attempt to the same daily request counter as the application.

## Storage and retrieval

An isolated Atlas record survived a client reconnect. The migration compared each SQLite record with its Atlas counterpart, including the account, knowledge, audit history and request reservations. The original database remains available as a pre-switch snapshot. The API passed readiness after switching. Do not automatically fail back to SQLite or overwrite newer Atlas records.

To repeat the migration in another installation, stop the API, keep DATABASE=sqlite and configure MONGODB_URI and DATABASE_NAME for an empty M0 destination. Run `python -m scripts.copy_to_atlas`. On success select DATABASE=mongo and restart. The copy never replaces destination records and refuses conflicting data. It is designed for this small single-worker project.

MiniLM produced 384-dimensional embeddings. FAISS retrieved the ledger manual for a collections query and the dialer manual for a calling-hours question. The second query reused both document vectors. This checks two examples, not general retrieval accuracy.

## Provider checks

The configured Gemini 2.5 Flash metadata endpoint responded but generation returned 404. The original Llama model was unavailable in the Groq catalog. A synthetic request failed over from Gemini to Groq GPT-OSS 20B and returned a validated feature classification. Gemini 3.1 Flash-Lite subsequently generated a valid classification directly. The selected model IDs are configured locally. Check [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing) and [Groq limits](https://console.groq.com/docs/rate-limits) for your own accounts before enabling live use.

Run `python -m evaluation.live` with EVALUATION_MODE=live for the process and FREE_TIER_CONFIRMED=true only for billing-disabled accounts. The script uses up to five attempts, saves a sanitized report to artifacts/live.json and stops if an inference is deferred. Ordinary tests and CI remain offline.

| Expected | Returned | Provider | Reported tokens | Time (ms) |
|---|---|---|---:|---:|
| Bug | Bug | Gemini | 736 | 2203 |
| Configuration | Configuration | Groq | 1056 | 1516 |
| Feature | Feature | Gemini | 829 | 2297 |
| Enhancement | Enhancement | Groq | 1319 | 1672 |
| Duplicate claim | Duplicate | Gemini | 766 | 1640 |

Five of five labels matched. Each provider saw different inputs. The requests were explicit synthetic examples, one per class. This is a connectivity and routing check, not a comparative accuracy estimate. See [offline evaluation](EVALUATION_REPORT.md) for the separate 25-case dataset.

## Scenario evidence

1. Gemini asked for clarification, selected collections and reproduced 250 versus 150. The approved candidate returned 150. The [draft PR](https://github.com/Chandrakant-Suman/IntelliResolve-Sandbox/pull/1) changed one strategy file. [PR CI](https://github.com/Chandrakant-Suman/IntelliResolve-Sandbox/actions/runs/49027722781) passed. No merge occurred.
2. The productivity request prompted a question. A baseline and target enabled discovery. Explicit synthetic stakeholder edits completed the brief before approval and [test issue creation](https://github.com/Chandrakant-Suman/IntelliResolve-Sandbox/issues/2).
3. The live agent selected the dialer and the policy check identified the intentional restriction at 19:00. The deterministic regression separately verifies a wrong initial label being revised.
4. Two contradictory visibility edits produced a conflict with both versions preserved. This check used structured human inputs.
5. Both report strategies failed validation. The workflow escalated with the failure evidence intact.

Read-only GitHub synchronization observed both items open and the PR in draft. Refresh from Tracker or wait for the 30-minute job. Remote state never substitutes for requester confirmation. The verification cases live outside the normal user workspace to avoid polluting its dashboard.
