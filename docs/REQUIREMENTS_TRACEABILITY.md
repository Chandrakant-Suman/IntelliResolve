# Assignment coverage
T is implemented and partially verified by tests/test_foundation.py on SQLite and fixture HTTP. R is partial. Remaining rows are not implemented. File and test columns give targets until verified.

ID | Outcome | Module | File | Acceptance test
---|---|---|---|---
A | Clarify intent, missing facts and assumptions across sessions without repetition | 2 | agent.py | resume and stop
B | Five categories with evidence and revision | 2,5 | agent.py | reclassify and link duplicate
C | Reproduce, inspect logs/API/data/source, diagnose, test, propose PR or escalate safely | 3 | sandbox | compare expected and actual
D | Users, impact, alternatives, dependencies, edge cases, metrics, versioned PRD and approved tickets | 4 | product.py | preserve prior commitments
E | Blockers, reminders, updates, validation and reopening | 5 | ownership.py | failed confirmation
F | Resolutions, documentation, PRDs, rules, stale evidence and corrections | 5 | knowledge.py | rank trusted sources
T | Persistence, observability, cost, recovery | 1 | app | restart and budget
H | Roles, human gates and audit | 6 | security.py | denied operation
S1 | Collection totals | 3 | sandbox | reconcile
S2 | Agent productivity | 4 | product.py | clarify baseline
S3 | Calling after 7 PM | 3 | sandbox | policy check
S4 | Contradictory stakeholders | 4 | product.py | block approval
S5 | Failed fix | 3 | sandbox | preserve failure
Q | Quality, latency, unseen inputs and faults | 7 | evaluation | repeatable scores
R | Source, CI, deployment, setup, limitations, decisions, interview and video | 1–8 | docs | clean install and live rehearsal
M2 partially implemented. app/agent.py tests/test_agent.py requirements.txt | route and persist structured conversation decisions
M3 partially implemented. app/engineering.py sandbox tests/test_engineering.py | reproduce sandbox defects and validate bounded strategy changes
M4 partially implemented. app/product.py tests/test_product.py | version PRDs and block conflicting approvals
M5 partially implemented. app/agent.py app/main.py app/knowledge.py app/ownership.py tests/test_ownership.py requirements.txt requirements-search.txt | retrieve scoped knowledge and track validation and reminders
M6 partially implemented. app/main.py app/api.py app/security.py tests/test_api.py frontend/streamlit_app.py requirements.txt | enforce role and version gates across API and Streamlit
M7 partially implemented. .github/workflows app/main.py tests/test_foundation.py frontend/streamlit_app.py requirements-dev.txt evaluation tests/test_workspace.py tests/test_evaluation.py | measure offline routing and verify the UI against a live local API
