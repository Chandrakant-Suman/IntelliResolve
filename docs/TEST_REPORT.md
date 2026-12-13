# Verification • 13 December 2026

Latest regression • 59 local tests passed at 90% statement coverage after the generated-fix change (static safety checks, isolated execution with timeout and crash containment, model and offline fix generation, failed-fix escalation, recovery after a documented rule, attempt limit, PR carrying the patched file). Previous regression • 44 local tests passed at 91% statement coverage after the agent-drafted PRD change (free-text drafting, conflict blocking and resolution, re-approval after change, model output downgrading, API role gates, rendered PRD in Streamlit). Previous regression • 41 local tests passed after the offline triage and sandbox changes (classifier explanations, revision by latest evidence, reported-hour parsing, unreproduced 18:00 claim, WhatsApp configuration probe, two-dataset evaluation). Earlier hardening regression • 32 local tests passed with 89% statement coverage (844 of 945 statements in app and sandbox), including sign-in throttling and log stream routing in tests/test_hardening.py. Bandit and pip-audit passed locally. Previous integration regression • 30 tests, 801 of 904 statements. See [live verification](LIVE_VERIFICATION.md) for separate external results. The following checkpoints are the earlier offline baseline.

Windows, Python 3.12.16, implementation be9c25f. The command python -m pytest -q --cov=app --cov=sandbox passed 22 tests in 16.52 seconds. Zero failed or skipped. Statement coverage was 736 of 829 (89%). Coverage excludes the frontend and evaluation script. Ruff check, Ruff format --check, git diff --cached --check and detect-secrets-hook on tracked paths passed locally.

| Module | Main commit | Local tests passed | GitHub Actions |
|---|---|---:|---|
| Foundation | a429e8e | 8 | [Passed](https://github.com/Chandrakant-Suman/IntelliResolve/actions/runs/49020081070) |
| Conversation | c14699c | 11 | [Passed](https://github.com/Chandrakant-Suman/IntelliResolve/actions/runs/49020307622) |
| Engineering | d425522 | 14 | [Passed](https://github.com/Chandrakant-Suman/IntelliResolve/actions/runs/49020418590) |
| Product | 3db659e | 15 | [Passed](https://github.com/Chandrakant-Suman/IntelliResolve/actions/runs/49020513692) |
| Ownership | 326469f | 16 | [Passed](https://github.com/Chandrakant-Suman/IntelliResolve/actions/runs/49020625353) |
| Access | 0104eb4 | 17 | [Passed](https://github.com/Chandrakant-Suman/IntelliResolve/actions/runs/49020861688) |
| Evaluation | 4cda3ea | 19 | [Passed](https://github.com/Chandrakant-Suman/IntelliResolve/actions/runs/49021219564) |
| Submission | be9c25f plus documentation | 22 | [Check final push](https://github.com/Chandrakant-Suman/IntelliResolve/actions/workflows/ci.yml) |

The Streamlit test starts an actual loopback Uvicorn server, signs in and submits two turns. SQLite tests cover restart, audit persistence, follow-up deduplication and owner validation. Model failure, model selection and GitHub publication use fixtures. See REQUIREMENTS_TRACEABILITY.md for scenario mappings. No claim of live model, remote sandbox, cloud or paid-service testing.

Earlier failures included a blocked Windows temporary directory, a test path resolved relative to tests/, and an empty login authorization header. Rerunning with normal temp access, correcting the path and omitting the header until authenticated resolved them.
