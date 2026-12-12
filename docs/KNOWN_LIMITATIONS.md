# Known limitations

- The offline classifier misclassified 11 of 25 examples. The separate five-case live check is too small to estimate accuracy. Model confidence is uncalibrated. Free access and quotas vary by account. Requests stop on budget exhaustion.
- One application process serializes mutations. Sessions expire on restart. A storage failure between writes can leave a partial action requiring reconciliation. No distributed locks, login rate limiting or tenant isolation. Use synthetic data only. Production secrets and real customer records are out of scope.
- Three synthetic probes cover ledger, reports and a fixed 19:00 calling check. No general code repair or production mutation. A temporary directory gives cleanup, not OS-level isolation. Only predefined strategies execute. Conflicts are field differences, including harmless paraphrases.
- FAISS and MiniLM were verified locally on two queries. Unavailable models fall back to lexical retrieval. Duplicate suggestions require review. The system does not retrain a model or ingest all historical PRDs automatically. Follow-ups require a running worker.
- GitHub draft publication and remote status checks were verified on IntelliResolve-Sandbox. Changes are limited to one strategy file. Interrupted publication still requires manual reconciliation. No branch protection was configured.
- No verified hosted app URL, cloud rollback, demonstration recording or release tag. Static and dependency scanning are absent. CI runs a tracked-file secret check and authorization regressions.
