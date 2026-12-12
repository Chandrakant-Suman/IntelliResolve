# Delivery controls

## Two repositories

All eight modules and deployment workflows live in [IntelliResolve](https://github.com/Chandrakant-Suman/IntelliResolve). [Sandbox CI](https://github.com/Chandrakant-Suman/IntelliResolve-Sandbox/actions/workflows/ci.yml) independently tests the synthetic ledger, aggregation strategies and policy boundary on pushes and PRs. It has no deployment job. Both repositories use standard public Linux runners.

Main CI compares its offline sandbox directory with the Git tree from the pinned sandbox revision. The app records that revision with investigation evidence and checks the repository ID, exact owner and repository name before publication. Draft PRs require the tested baseline to remain current. If sandbox main changes, review the changes, refresh the local fixture and update the revision in app/github.py and the CI checkout together. Re-run the investigation and approval workflow. No remote Python is dynamically imported.

Runtime publication requires a dedicated SANDBOX_GITHUB_TOKEN restricted to IntelliResolve-Sandbox. Leave it unset for offline work. Use only the permissions required for the selected feature (issues, or contents and pull requests). Never provide the runtime with a developer credential. Local Git and Actions deployment credentials are separate.

[Continuous integration](https://github.com/Chandrakant-Suman/IntelliResolve/actions/workflows/ci.yml) runs on main and development pushes, pull requests to main, and manual dispatch. Each branch cancels obsolete runs. The standard Linux job has read-only repository access and a 12-minute timeout. Python 3.12 installs the development requirements with pip caching. Ruff, format checks, pytest with coverage, deterministic evaluation and tracked-file secret scanning run without application secrets. The one-day test-report artifact includes JUnit, coverage and evaluation results. Monitor storage under [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

The separate manual offline evaluation workflow emits CSV and JSON and exercises the mandatory scenarios. No live models run in Actions. Local checks use the same tools. Static analysis and dependency scanning are outstanding.

The backend workflow is triggered by CI completion and checks the event, branch, repository, successful conclusion and opt-in flag. A serialized deployment compares current main with the CI SHA before submitting that revision to Render. The smoke step checks /ready for a matching revision and /health for a successful HTTP response. The workflow does not deploy Streamlit. See [setup and rollback](DEPLOYMENT.md).

Inspect the CI job summary and individual steps for trigger, run ID, branch, revision, duration and errors. Skipped deployment jobs provide no deployment evidence. Repository branch protection has not been configured.
