# Runtime events
Development writes rotating logs/application.jsonl with every event, plus focused copies: audit.jsonl (logins and state transitions), tools.jsonl (sandbox reads, patch validation, retrieval and publication), agent.jsonl (classifications and provider calls) and errors.jsonl (ERROR and above). Each file rotates at 1 MB with three backups. Other environments write JSON to stdout. Locate a request by X-Request-ID. Only instrumented fields are retained. Keep event names and tool labels constant. Example subset with synthetic ID

```json
{"event":"request","correlation_id":"example","status":200}
```

Audit records live in the selected database. Use IDs and state labels only. Application writes are append-only. Database administrators retain direct access.
