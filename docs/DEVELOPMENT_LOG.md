# Development log

Implementation 116e745 was pushed to main under Chandrakant Suman. [CI run 49028285025](https://github.com/Chandrakant-Suman/IntelliResolve/actions/runs/49028285025) passed. The API reported ready after restarting with Atlas and Streamlit passed its health check.

13 December 2026 • Verified the live integrations. Replaced unavailable model IDs in the ignored local configuration, added namespaced Groq model lookup and recorded usage. Verified the SQLite copy before switching to Atlas. Verified local semantic retrieval, both sandbox publications and read-only status tracking. See LIVE_VERIFICATION.md for results and scope. Offline suite passed 30 tests.

13 December 2026 • Connected IntelliResolve-Sandbox. Pushed its synthetic service and read-only CI in 6eda4ba. Two local tests passed and GitHub run 49022508219 succeeded. Both repository fixture trees matched. Main now rejects unrelated repositories and stale fixtures. Publication remains opt-in with mock HTTP regression tests. Added an index check for empty credential placeholders.

13 December 2026 • Final verification. M7 4cda3ea on main passed CI 49021219564 after 19 local tests. M8 be9c25f adds GitHub HTTP publication, service-level patch validation, automatic discovery notes and recovery checks. Local regression passed 22 tests at 89% coverage. See TEST_REPORT.md for command results and commit checkpoints. Author and committer matched Chandrakant Suman on all eight implementation commits. The final documentation push and CI are tracked by GitHub. Remaining external actions are in SUBMISSION_READINESS.md.

M1 report • Local service implemented. See CHANGELOG, TEST_REPORT and KNOWN_LIMITATIONS. Windows restricted pytest temp access, so tests ran with ordinary user permissions. No external models or paid services used. CI and push pending at this checkpoint. M2 depends on storage and provider validation.

13 December 2026 • M1. Reviewed all assignment pages and README at b2286cd. Git profile matches origin owner. Registered Python 3.12 path missing. Provisioning project environment with uv.
13 Dec 2026. M1 a429e8e pushed by Chandrakant Suman. CI 49020081070 passed with eight local tests. M2 route and persist structured conversation decisions. Run pytest, Ruff and detect-secrets before push. Results tracked by CI.
13 Dec 2026. M2 c14699c pushed. CI 49020307622 passed. Local suite 11 passed. M3 reproduce sandbox defects and validate bounded strategy changes. Run pytest, Ruff and detect-secrets before push. Results tracked by CI.
13 Dec 2026. M3 d425522 pushed. CI 49020418590 passed. Local suite 14 passed. M4 version PRDs and block conflicting approvals. Run pytest, Ruff and detect-secrets before push. Results tracked by CI.
13 Dec 2026. M4 3db659e pushed. CI 49020513692 passed. Local suite 15 passed. M5 retrieve scoped knowledge and track validation and reminders. Run pytest, Ruff and detect-secrets before push. Results tracked by CI.
13 Dec 2026. M5 326469f pushed. CI 49020625353 passed. Local suite 16 passed. M6 enforce role and version gates across API and Streamlit. Run pytest, Ruff and detect-secrets before push. Results tracked by CI.
13 Dec 2026. M6 0104eb4 pushed. CI 49020861688 passed. Local suite 17 passed. UI test found and fixed empty bearer header. M7 measure offline routing and verify the UI against a live local API. Run pytest, Ruff and detect-secrets before push. Results tracked by CI.

13 December 2026 • Post-M8 hardening. Confirmed all eight modules were pushed with passing CI. Closed three gaps recorded in SECURITY.md and KNOWN_LIMITATIONS.md: sign-in throttling (HTTP 429 after 5 account or 20 client failures in 15 minutes, audited), Bandit and pip-audit in CI, and focused rotating log streams. Bandit raised one medium, low-confidence SQL construction finding and three low subprocess findings. All four were reviewed as false positives and suppressed inline with justification. pip-audit found no known vulnerabilities in runtime, development or optional search requirements. Added render.yaml for the free backend. Local suite passed 32 tests at 89% coverage.
