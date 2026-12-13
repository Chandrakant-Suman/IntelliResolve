# Changes

## Agent transcripts
Added scripts/agent_transcripts.py and docs/AGENT_TRANSCRIPTS.md, a transcript generated from actual runs of all five scenarios and unseen inputs, and a test that regenerates it. Product requests no longer report an investigation tool.

## Private password reset
Added python -m app.security NAME --reset, which reads a new password twice with hidden typing and stores only its Argon2 hash. Added an end-to-end permission matrix test for every role.

## Generated code fixes
Replaced predefined strategy values with generated code. The sandbox has real defective functions and trusted acceptance cases. A model, or an offline syntax-tree search, writes replacement functions. After approval each one passes a static check and runs in a restricted separate process with bounded, failure-driven retries. Undocumented business rules lead to escalation with a question. Draft PRs carry the patched sandbox/ledger.py. IntelliResolve-Sandbox is pinned at 0a89a6a.

## Agent-drafted PRDs
The agent now drafts and versions the full PRD from free-form statements by any role, separating stated, proposed and agreed items, detecting stakeholder contradictions, deriving metrics only from stated numbers and creating one ticket per requirement after independent approval. The field dropdown was removed from the Requirements tab.

## Offline triage and sandbox
Replaced last-keyword-wins rules with weighted, explained cues (app/rules.py) and added a 30-case held-out evaluation set. Added a WhatsApp dispatch probe with an intentional missing template configuration, parsed the reported hour for the dialer probe, and pinned IntelliResolve-Sandbox 436ebfe.

## Hardening
Added per-account and per-client sign-in throttling with audit records, focused audit, tools, agent and error log streams, a classification log event, Bandit and pip-audit CI stages and a Render Blueprint with automatic deploys off.

## Live integrations
Added Atlas migration verification, Groq catalog support, model usage tracking, cached MiniLM document vectors, a bounded live evaluation and read-only GitHub status synchronization.

## Repository separation
Pinned the independent sandbox baseline for investigation and draft publication. Added repository identity, fixture parity and staged template checks.

## M8
Added disposable API-level patch retesting, evidence-bound draft PR publication, GitHub issue publication, initial product briefs, offline test isolation, recovery tests, setup and submission documentation.

## M1
Added service health, validated settings, persistent records, audit, model adapters, status UI and continuous integration.
M2 route and persist structured conversation decisions
M3 reproduce sandbox defects and validate bounded strategy changes
M4 version PRDs and block conflicting approvals
M5 retrieve scoped knowledge and track validation and reminders
M6 enforce role and version gates across API and Streamlit
M7 measure offline routing and verify the UI against a live local API
