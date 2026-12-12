
# IntelliResolve

> Understand. Investigate. Resolve. Automate.

## Overview

IntelliResolve is an autonomous AI-powered product and engineering agent designed to understand business problems, gather requirements, investigate bugs, and manage issues from identification to resolution.

## Planned Features

- Intelligent requirement gathering through AI-driven conversations.
- Automated issue classification and duplicate detection.
- Autonomous bug investigation, resolution, and testing.
- Product Requirement Document (PRD) generation.
- Engineering ticket creation and progress tracking.
- Persistent memory and context management.
- Human-in-the-loop approval and role-based access control.
- AI evaluation, failure recovery, and audit logging.

## Project Objective

Reduce manual intervention in product and engineering workflows while ensuring reliability, transparency, and accountability through Agentic AI.

## Development Status

Module 1 provides the service foundation. See [coverage](docs/REQUIREMENTS_TRACEABILITY.md) and [limitations](docs/KNOWN_LIMITATIONS.md).

### Local setup (PowerShell, Python 3.12)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app
```

In another terminal run `.\.venv\Scripts\python.exe -m streamlit run frontend/streamlit_app.py`. Check http://127.0.0.1:8000/ready and http://localhost:8501. SQLite works without credentials. For optional settings copy .env.example to .env. Keep free-tier confirmation off until every configured model and account is verified to have billing disabled. Set DATABASE=mongo and MONGODB_URI together to select MongoDB before startup.

## Author

**Chandrakant Suman**  
B.Tech - Computer Science and Engineering  
MNNIT Allahabad
