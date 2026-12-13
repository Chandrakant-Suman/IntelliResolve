# Decisions

## ADR 13 • Generated code fixes with isolated, bounded testing

Context: a fix was a choice between two predefined strategy values, so the agent never wrote code and the failed-fix scenario was scripted. Options considered: (a) keep predefined strategies; (b) execute model code in the API process; (c) a container per candidate; (d) a separate restricted interpreter with static checks. Selected (d) because Docker is not available on the free hosts and (b) would expose credentials. The sandbox now holds real defective functions (sandbox/ledger.py) and trusted cases (sandbox/acceptance.json). A configured free model writes replacement functions. Without one, an offline search rewrites the defective function's own syntax tree using hypotheses from evidence (repeated IDs, non-paid rows) and from failing tests (reversed payments). Each candidate must define exactly one function with the same signature, contain no imports, dunder names or dangerous builtins, and only use a small set of attributes. It then runs via `python -I -S` with an empty environment, a temporary directory, a timeout, only pure builtins and, on Linux, memory, CPU and file-size limits. A person authorizes testing up to MAX_PATCH_ATTEMPTS candidates. When a failure depends on an undocumented business rule, the agent escalates with a question instead of inventing semantics. Documenting the rule in Knowledge lets the next attempt recover. Trade-offs: the process limits are not an OS security boundary. The static check is the main control and rejects some valid code. The offline search only understands `sum(...)`-style aggregations. Service-level behaviour of a patched file is verified by sandbox CI on the PR branch, not in the API process.

## ADR 12 • Agent-drafted PRDs from free-form input

Context: product discovery required a person to choose a field and type a value for each of 13 fields, so the agent did not behave like a product manager and people could not write naturally. Options considered: keep structured fields with model suggestions, let a model write the whole PRD unchecked, or have the agent draft every section while keeping a strict line between what people said and what the agent suggests. Selected the third. Each sentence is sorted into a section and stored verbatim with its author (stated). Everything the agent adds is a proposal until an independent approver accepts a version, which turns proposals into agreed items. A model can contribute items, but a stated item without an exact quote is downgraded. A named technology ("AI") is recorded as the requested solution and challenged with alternatives instead of becoming a requirement. Contradictions with another person's stated or agreed item open a conflict that blocks approval. Trade-offs: offline sorting is keyword-based and the contradiction check is deliberately conservative. Material changes after approval mark tickets "needs re-approval" instead of editing them. Human gates are unchanged: independent approval, PM or approver resolution, admin publication.

## ADR 11 • Explainable offline triage and a configuration probe

Context: the offline rules let the last matching keyword decide, scoring 14/25 on development cases and 9/30 on a new held-out set. Interviewers will try unseen statements, possibly with no model key. Options considered: a small trained classifier (needs labelled data and adds a model artifact), embedding similarity to labelled exemplars (needs the optional encoder, which may not fit free hosting), or weighted cue phrases with margin-based confidence. Selected weighted cues in app/rules.py: no new dependency, deterministic, and every decision names the cues that drove it. The latest message is weighted twice so new evidence revises earlier labels. Trade-off: keyword methods miss domain idioms such as "broken promises", and accuracy figures are optimistic because the cues were written by the author of the test cases (see EVALUATION_REPORT.md).

The sandbox gained a WhatsApp dispatch with an intentionally empty template_id, so a delivery complaint is reclassified as configuration from API, database and configuration evidence. The agent recommends an admin change and never edits configuration. The dialer probe now reads the reported hour ("after 6 PM" checks 18:00), so a claim the sandbox does not reproduce stays an unconfirmed bug instead of always matching the 19:00 policy. Both repositories were updated together and the pinned sandbox revision moved to 436ebfe. Evidence recorded against the earlier revision must be re-investigated before publication.

## ADR 10 • Hardening before hosting

Context: the security notes required login throttling before any public deployment, and CI lacked static and dependency scanning. Options considered: a reverse-proxy rate limiter, a third-party limiter package, or an in-process sliding window. Selected an in-process window (5 failed sign-ins per account, 20 per client address, 15 minutes, HTTP 429 with Retry-After) because the service already runs as one worker, it needs no new dependency or paid edge service, and every rejection is audited. Trade-off: counters reset on restart and are not shared across workers. Selected Bandit and pip-audit because both are free, run on standard runners and fail the job on findings. Runtime logs are now split into focused rotating streams (audit, tools, agent, errors) alongside application.jsonl, so investigation does not require filtering one file. A Render Blueprint with automatic deploys off keeps the CI-gated deploy hook as the only deployment path.

## ADR 9 • Live integrations

Use an explicit non-overwriting Atlas migration instead of automatic fallback to preserve identity, approvals and request budgets. Verify provider generation separately from catalog access. Only the dedicated sandbox receives approved publications. Read-only status synchronization extends ADR 5 without allowing remote closure to substitute for human validation. Isolate synthetic evaluation cases but share the live daily counter to prevent budget bypass.

## ADR 8 • Reviewed integrations

The final integration extends the local-only decisions in ADRs 3 and 4. An admin may explicitly publish an approved ticket or tested fix to a separately configured sandbox. An intent record prevents automatic retries after ambiguous responses. The trade-off is manual reconciliation. No automatic merge, production write or paid service is needed.

## System trade-offs

- A single graph and Streamlit keep Windows setup and role checks manageable compared with separate agents and a custom browser client. This limits throughput and custom interaction design.
- Gemini and Groq use a common validated schema. Offline operation keeps the application usable without billing access, with weaker interpretation. Local vectors avoid managed search fees but can consume substantial memory.
- The evaluation uses inspectable labels and assertions instead of a paid judge. Its curated inputs cannot establish generalization.
- CI targets standard Linux runners in a public repository. A successful main SHA is required before an opt-in backend deploy. Manual frontend promotion avoids assuming that connected-branch deployment waits for CI. A reviewed revert preserves history.

## ADR 1 • Data ownership

Use one FastAPI process and explicit storage selection. SQLite keeps local runs free and reproducible. Mongo supports shared hosting. Automatic failover could split approvals across databases. Fail closed instead and accept downtime. Keep credentials server-side. Add packages only when they own executable behavior.
ADR 2 Use bounded LangGraph turns with explicit offline heuristics to avoid mandatory API costs. Offline interpretation is limited and confidence is uncalibrated.
ADR 3 Use disposable synthetic SQLite fixtures and allowlisted strategy diffs. No generated code execution or remote PR publication. Superseded by ADR 13. The dialer probe originally checked hour 19 only. ADR 11 reads the reported hour instead.
ADR 4 Require structured field edits and independent review. Conservative field conflicts need human resolution. Tickets stay local.
ADR 5 Local model and FAISS optional for memory limits. Lexical fallback tested. Similarity flags candidates only. Single scheduler process with daily in-app reminders. No remote sync.
ADR 6 Argon2 and expiring in-memory sessions avoid stored bearer credentials. Single-process staff workspace only. See SECURITY.md for limitations.
ADR 7 Keep deterministic tests separate from live inference. Deployment is opt-in and exact-SHA gated. Coverage and secret checks run in CI. Static and dependency scans are covered in ADR 10.
