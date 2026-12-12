# Submission readiness • 13 December 2026

**Local demonstration ready. External verification incomplete.**

The [source repository](https://github.com/Chandrakant-Suman/IntelliResolve) contains a Windows setup guide, application, disposable fixture, tests, model adapters, CI and opt-in deployment workflows. See [tests and module checkpoints](TEST_REPORT.md), [requirements](REQUIREMENTS_TRACEABILITY.md), [architecture](ARCHITECTURE.md), [decisions](DECISION_LOG.md), [evaluation](EVALUATION_REPORT.md) and [limitations](KNOWN_LIMITATIONS.md).

## Verified locally
- Offline workflow and labeled inference fallback, with provider responses substituted in tests.
- Five assignment scenarios with synthetic inputs. Sign-in and the collection conversation were also exercised through Streamlit.
- Authenticated actions, persistent records, local ticket creation, strategy tests, rollback by disposal, escalation and requester confirmation.
- Deterministic regression and evaluation outputs. The offline classifier remains a weak baseline.

## Manual and external actions
1. Provision synthetic accounts using the README. Rehearse the [script](DEMO_SCRIPT.md) and record the real walkthrough. No recording is supplied.
2. For live AI, authorize only billing-disabled providers and rerun representative cases. Inspect classification quality and any unsupported claims before presenting the result as AI performance.
3. The [dedicated sandbox](https://github.com/Chandrakant-Suman/IntelliResolve-Sandbox) has independent CI. Live publication requires a sandbox-only credential and independent approval. Reconcile any interrupted action manually. No issue or PR was created by the application during tests.
4. For a public deployment, address [access limitations](SECURITY.md) and supply approved free hosting, persistent storage and deployment settings. Verify the deployed revision, storage, frontend and rollback using [the runbook](DEPLOYMENT.md).
5. Review unresolved engineering items before release. Remote status sync, fully automatic PRD discovery, generic code repair, static and dependency checks and production operational hardening remain incomplete. No release tag or public deployment is claimed.

Use [the interview guide](INTERVIEW_GUIDE.md) to rehearse trade-offs and live changes.
