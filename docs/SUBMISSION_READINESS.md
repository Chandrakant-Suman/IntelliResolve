# Submission readiness • 13 December 2026

**Local demonstration and live integrations verified. Public hosting and recording remain outstanding.**

The [source repository](https://github.com/Chandrakant-Suman/IntelliResolve) contains a Windows setup guide, application, disposable fixture, tests, model adapters, CI and opt-in deployment workflows. See [tests and module checkpoints](TEST_REPORT.md), [requirements](REQUIREMENTS_TRACEABILITY.md), [architecture](ARCHITECTURE.md), [decisions](DECISION_LOG.md), [evaluation](EVALUATION_REPORT.md) and [limitations](KNOWN_LIMITATIONS.md).

## Verified locally
- Offline workflow and labeled inference fallback, with provider responses substituted in tests.
- Five assignment scenarios with synthetic inputs. Sign-in and the collection conversation were also exercised through Streamlit.
- Authenticated actions, persistent records, local ticket creation, generated fix tests, rollback by disposal, escalation and requester confirmation.
- Deterministic regression and evaluation outputs. The offline classifier was revised with explainable weighted cues. Its accuracy figures are optimistic.

## Manual and external actions
1. Provision synthetic accounts using the README. Rehearse the [script](DEMO_SCRIPT.md) and record the real walkthrough. No recording is supplied.
2. Review the [live checks](LIVE_VERIFICATION.md). The five-example smoke test does not establish general accuracy. Recheck free access before repeating it.
3. [Sandbox PR #1](https://github.com/Chandrakant-Suman/IntelliResolve-Sandbox/pull/1) was closed unmerged on 13 December 2026 because it changed the retired strategy file. Review [test issue #2](https://github.com/Chandrakant-Suman/IntelliResolve-Sandbox/issues/2). A new draft PR comes from the next approved, tested fix.
4. For a public deployment, address [access limitations](SECURITY.md) and supply approved free hosting, persistent storage and deployment settings. Verify the deployed revision, storage, frontend and rollback using [the runbook](DEPLOYMENT.md).
5. Review unresolved engineering items before release. Repair beyond the synthetic ledger and multi-worker operational hardening remain incomplete. Login throttling, Bandit and pip-audit were added on 13 December 2026. No release tag or public deployment is claimed.

Use [the interview guide](INTERVIEW_GUIDE.md) to rehearse trade-offs and live changes.
