# Delivery controls

[Continuous integration](https://github.com/Chandrakant-Suman/IntelliResolve/actions/workflows/ci.yml) runs on main and development pushes, pull requests to main, and manual dispatch. Each branch cancels obsolete runs. The standard Linux job has read-only repository access and a 12-minute timeout. Python 3.12 installs the development requirements with pip caching. Ruff, format checks, pytest with coverage, deterministic evaluation and tracked-file secret scanning run without application secrets. The one-day test-report artifact includes JUnit, coverage and evaluation results. Monitor storage under [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

The separate manual offline evaluation workflow emits CSV and JSON and exercises the mandatory scenarios. No live models run in Actions. Local checks use the same tools. Static analysis and dependency scanning are outstanding.

The backend workflow is triggered by CI completion and checks the event, branch, repository, successful conclusion and opt-in flag. A serialized deployment compares current main with the CI SHA before submitting that revision to Render. The smoke step checks /ready for a matching revision and /health for a successful HTTP response. The workflow does not deploy Streamlit. See [setup and rollback](DEPLOYMENT.md).

Inspect the CI job summary and individual steps for trigger, run ID, branch, revision, duration and errors. Skipped deployment jobs provide no deployment evidence. Repository branch protection has not been configured.
