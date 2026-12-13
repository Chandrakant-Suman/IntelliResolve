# Assignment traceability • 13 December 2026

Use the [demo](DEMO_SCRIPT.md) for reproduction and [test report](TEST_REPORT.md) for recorded runs. Paths are relative to the repository. Verification applies to the local configuration.

ID | Requirement | Module and implementation | Evidence and demonstration | Status and limits
---|---|---|---|---
A | Interpret intent, challenge assumptions, remember replies, stop clarifying | 2 app/agent.py | tests/test_agent.py revision and bound, S2 | Partially implemented. Offline rules can ask irrelevant questions
B | Five labels, explanation, revision | 2,5 app/agent.py and knowledge.py | test_categories, test_revision, test_policy | Partially implemented. Duplicate candidates require review
C | Reproduce, investigate, test, publish a PR or escalate | 3,8 app/engineering.py and github.py | test_engineering.py, test_publication.py and LIVE_VERIFICATION.md | Implemented and verified for synthetic service and approved sandbox PR
D | Objectives, users, metrics, dependencies, alternatives, risks, versions and tickets | 4,8 app/product.py | tests/test_product.py, test_free_text_requirements_over_api, S2 and S4 | Implemented and verified offline. Agent drafts every section from free text, labels stated versus proposed items, versions each change and creates one ticket per requirement after independent approval. Model drafting is validated (unquoted facts downgraded) but only tested with a substituted provider
E | Follow-ups, blockers, updates, confirmation, reopening | 5 app/ownership.py and github.py | test_owner, test_live_opt_in_and_status_refresh and Tracker | Implemented but partially verified. Manual remote refresh tested, scheduled delivery depends on uptime
F | Rules, history, duplicate evidence, corrections and outdated knowledge | 5 app/knowledge.py | test_owner and Knowledge | Partially implemented. Latest per source, no cross-source conflict resolution
T | Dynamic graph, storage, tool selection, recovery and cost | 1–5 app/store.py, providers.py, agent.py | test_integrations.py, LIVE_VERIFICATION.md | Implemented but partially verified. Atlas copy and live provider failover verified
H | Authorization, audit, human gates | 6 app/api.py, security.py, events.py | tests/test_api.py and test_restart | Implemented and verified for single-worker local use
O | Operational and configuration issue | 3 app/engineering.py, sandbox/service.py | test_whatsapp_configuration, report a WhatsApp delivery complaint with a count | Implemented and verified on fixture. Diagnosis only, no configuration change
S1 | Dashboard discrepancy | 3,7 sandbox/service.py | test_workspace and test_resolution, compare 250 with 150 | Implemented and verified on fixture
S2 | Agent productivity | 2,4 app/agent.py and product.py | test_agent_drafts_prd_from_free_text, answer the baseline question in your own words | Implemented and verified offline. Agent drafts the PRD, challenges the AI solution with alternatives and derives the 10 to 5 minute metric from stated numbers
S3 | Calling restriction | 3 app/engineering.py | test_policy, inspect revised decision | Implemented and verified on fixture. Reported hour parsed; 18:00 claims are not reproduced (test_policy_not_reproduced_before_cutoff)
S4 | Stakeholder disagreement | 4 app/product.py | test_stakeholder_conflict_blocks_and_resolves, two people write contradicting statements | Implemented and verified offline for antonym, negation and numeric contradictions
S5 | Failed correction | 3 app/engineering.py | test_resolution report variant, inspect both attempts | Implemented and verified for two bounded strategies
Q | Classification quality and failure cases | 7 evaluation/run.py and live.py | EVALUATION_REPORT.md, LIVE_VERIFICATION.md | Implemented but partially verified. Five live labels, 25 development and 30 held-out offline cases. Held-out figure is optimistic
R | Deployable source, commits, setup, architecture, trade-offs, limitations | 1–8 README, docs, .github/workflows | CI and local smoke test | Implemented but partially verified. Cloud deployment blocked by external dependency
V | Short recording and technical defense | 8 DEMO_SCRIPT.md and INTERVIEW_GUIDE.md | Follow recording guide | Recording not implemented. Requires actual presenter
