# IntelliResolve

[![CI](https://github.com/Chandrakant-Suman/IntelliResolve/actions/workflows/ci.yml/badge.svg)](https://github.com/Chandrakant-Suman/IntelliResolve/actions/workflows/ci.yml)

A requester says the dashboard is wrong. IntelliResolve asks for an example, reconciles a synthetic ledger with the API and proposes a change for review. Product requests take a separate path through discovery, versioned requirements, conflict resolution and stakeholder approval. The requester can confirm the outcome or reopen the issue.

```mermaid
flowchart LR
 UI[Streamlit] --> API[FastAPI and RBAC]
 API --> Graph[LangGraph]
 Graph --> Storage[(SQLite or MongoDB)]
 Graph --> Evidence[Fixture API and ledger]
 Graph --> Brief[Versioned PRD]
 Evidence --> Review[Human review]
 Brief --> Review
 Review --> Tracker --> Validation
```

## Run locally on Windows

Use Python 3.12. From the repository root in PowerShell, skip environment creation and installation if the project environment is already provisioned.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

If the Python launcher has a stale path, use a working Python 3.12 executable or `uv venv --python 3.12 .venv` followed by `uv pip install -r requirements-dev.txt`. Provision each synthetic account once. Enter a different private password of at least 12 characters at each prompt.

```powershell
$python = ".\.venv\Scripts\python.exe"
& $python -m app.security requester1 requester
& $python -m app.security product1 pm
& $python -m app.security reviewer1 approver
& $python -m app.security engineer1 engineer
& $python -m app.security admin1 admin
$env:SANDBOX_MODE = "fixture"
& $python -m uvicorn app.main:app
```

To change a password later, run `& $python -m app.security NAME --reset`. It asks for the new password twice with hidden typing. Only the Argon2 hash is stored, and the reset is not written to the audit trail or logs. Sessions already open stay valid until they expire after an hour; restart the API to sign everyone out at once.

Check [readiness](http://127.0.0.1:8000/ready). In a second PowerShell terminal start the [workspace](http://localhost:8501).

```powershell
.\.venv\Scripts\python.exe -m streamlit run frontend/streamlit_app.py
```

Sign in as requester1 and follow the [seven-minute walkthrough](docs/DEMO_SCRIPT.md). Use a separate session for review. Every probe gets a fresh disposable fixture. Production data is never needed.

## Configuration and integrations

Defaults use SQLite and offline rules. Copy .env.example to .env only for overrides. Select DATABASE=mongo with MONGODB_URI before starting either the CLI or server. There is no automatic migration. See [access roles](docs/SECURITY.md).

- **Inference** • Pair GEMINI_MODEL and GEMINI_API_KEY or GROQ_MODEL and GROQ_API_KEY. Confirm model support and billing-disabled access against [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing) and [Groq limits](https://console.groq.com/docs/rate-limits) before setting FREE_TIER_CONFIRMED=true. This is operator confirmation. The app cannot detect billing status. Keep all values empty for the offline demo.
- **Knowledge** • Optional requirements-search.txt enables local MiniLM with FAISS when model files are cached. Otherwise search uses words in common.
- **GitHub** • Only [IntelliResolve-Sandbox](https://github.com/Chandrakant-Suman/IntelliResolve-Sandbox) accepts runtime publications. Default output is a local ticket or downloadable diff. For publication, configure SANDBOX_GITHUB_TOKEN in the backend environment with access only to that sandbox. The app ignores GITHUB_TOKEN. An independent admin publishes explicitly after review. Pull requests are drafts and never auto-merged. See [CI and fixture updates](docs/CICD.md).

Keep .env.example blank for credentials. Put private settings in an ignored .env. Run `python scripts/check_template.py` after staging changes to verify the indexed template before committing.
- **Agent transcripts** • [docs/AGENT_TRANSCRIPTS.md](docs/AGENT_TRANSCRIPTS.md) records real runs of all five assignment scenarios and unseen inputs: every exchange, decision, piece of evidence, generated fix, test attempt and approval. Regenerate it with `.\.venv\Scripts\python.exe -m scripts.agent_transcripts` (offline rules) or add `--live` to use the configured free model.
- **Verification** • Run `.\.venv\Scripts\python.exe -m evaluation.run` for JSON and CSV. [Evaluation](docs/EVALUATION_REPORT.md) records offline accuracy of 25/25 on the development set and 29/30 on a held-out set, both optimistic (see its contamination note). See [tests](docs/TEST_REPORT.md), [architecture](docs/ARCHITECTURE.md), [decisions](docs/DECISION_LOG.md), [coverage by requirement](docs/REQUIREMENTS_TRACEABILITY.md) and [limits](docs/KNOWN_LIMITATIONS.md).
- **Live integrations** • [Verification and migration instructions](docs/LIVE_VERIFICATION.md) cover Atlas, Gemini, Groq, MiniLM, FAISS, sandbox publication and read-only status tracking.
- **Delivery** • [CI](docs/CICD.md) checks pushes and pull requests. [Deployment and rollback](docs/DEPLOYMENT.md) describe the opt-in backend gate. No hosted application is verified.

## Author

**Chandrakant Suman**
B.Tech - Computer Science and Engineering
MNNIT Allahabad

AI assistance was used for implementation, documentation and test generation.
