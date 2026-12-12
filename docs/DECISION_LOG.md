# Decisions

## ADR 1 • Data ownership

Use one FastAPI process and explicit storage selection. SQLite keeps local runs free and reproducible. Mongo supports shared hosting. Automatic failover could split approvals across databases. Fail closed instead and accept downtime. Keep credentials server-side. Add packages only when they own executable behavior.
ADR 2 Use bounded LangGraph turns with explicit offline heuristics to avoid mandatory API costs. Offline interpretation is limited and confidence is uncalibrated.
ADR 3 Use disposable synthetic SQLite fixtures and allowlisted strategy diffs. No generated code execution or remote PR publication. Dialer probe checks hour 19 only.
ADR 4 Require structured field edits and independent review. Conservative field conflicts need human resolution. Tickets stay local.
ADR 5 Local model and FAISS optional for memory limits. Lexical fallback tested. Similarity flags candidates only. Single scheduler process with daily in-app reminders. No remote sync.
ADR 6 Argon2 and expiring in-memory sessions avoid stored bearer credentials. Single-process staff workspace only. See SECURITY.md for limitations.
ADR 7 Keep deterministic tests separate from live inference. Deployment is opt-in and exact-SHA gated. Coverage and secret checks run in CI. Static and dependency scans are not included.
