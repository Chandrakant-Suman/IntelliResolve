# Assignment traceability • 13 December 2026

Use the [demo](DEMO_SCRIPT.md) for reproduction and [test report](TEST_REPORT.md) for recorded runs. Paths are relative to the repository. Verification applies to the local configuration.

ID | Requirement | Module and implementation | Evidence and demonstration | Status and limits
---|---|---|---|---
A | Interpret intent, challenge assumptions, remember replies, stop clarifying | 2 app/agent.py | tests/test_agent.py revision and bound, S2 | Partially implemented. Offline rules can ask irrelevant questions
B | Five labels, explanation, revision | 2,5 app/agent.py and knowledge.py | test_categories, test_revision, test_policy | Partially implemented. Duplicate candidates require review
C | Reproduce, inspect API, records, source and logs, test, review or escalate | 3,8 app/engineering.py, sandbox/service.py, app/github.py | tests/test_engineering.py and test_publication.py | Implemented but partially verified. Synthetic services and fixture GitHub responses
D | Objectives, users, metrics, dependencies, alternatives, risks, versions and tickets | 4,8 app/product.py | test_stakeholders, S2 and S4 | Partially implemented. Structured edits need human input
E | Follow-ups, blockers, updates, confirmation, reopening | 5 app/ownership.py | test_owner, Tracker | Partially implemented. In-app updates only, no remote status sync
F | Rules, history, duplicate evidence, corrections and outdated knowledge | 5 app/knowledge.py | test_owner and Knowledge | Partially implemented. Latest per source, no cross-source conflict resolution
T | Dynamic graph, persistence, tool selection, recovery, latency and cost | 1–5 app/store.py, providers.py, agent.py | tests/test_foundation.py and test_agent.py | Implemented but partially verified. SQLite and mock HTTP tested
H | Authorization, audit, human gates | 6 app/api.py, security.py, events.py | tests/test_api.py and test_restart | Implemented and verified for single-worker local use
S1 | Dashboard discrepancy | 3,7 sandbox/service.py | test_workspace and test_resolution, compare 250 with 150 | Implemented and verified on fixture
S2 | Agent productivity | 2,4 app/agent.py and product.py | test_stakeholders, enter baseline in conversation | Implemented but partially verified. Human fills brief
S3 | Calling restriction | 3 app/engineering.py | test_policy, inspect revised decision | Implemented and verified for 19:00 fixture
S4 | Stakeholder disagreement | 4 app/product.py | test_stakeholders, compare conflicting versions | Implemented and verified for one structured field
S5 | Failed correction | 3 app/engineering.py | test_resolution report variant, inspect both attempts | Implemented and verified for two bounded strategies
Q | Classification quality and failure cases | 7 evaluation/run.py, tests | test_report, EVALUATION_REPORT.md | Partially implemented. No live model scores
R | Deployable source, commits, setup, architecture, trade-offs, limitations | 1–8 README, docs, .github/workflows | CI and local smoke test | Implemented but partially verified. Cloud deployment blocked by external dependency
V | Short recording and technical defense | 8 DEMO_SCRIPT.md and INTERVIEW_GUIDE.md | Follow recording guide | Recording not implemented. Requires actual presenter
