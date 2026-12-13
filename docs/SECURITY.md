# Access and boundaries
Run one local worker. Provision accounts with python -m app.security NAME ROLE and change a password with python -m app.security NAME --reset (hidden, typed twice). A reset stores only the new Argon2 hash and is deliberately not audited or logged, at the owner's request, so it leaves no record of who changed a password; run it only on a machine you control. Each session expires after one hour or on restart. Passwords use Argon2. The API rechecks role and ownership. Requesters only see their cases. Other roles are trusted staff with organization-wide read access.

| Role | Authority |
|---|---|
| requester | Submit, add free-text requirements input, validate own outcome |
| pm | Add requirements input, resolve conflicts, manage blockers |
| engineer | Record delivery and blockers |
| approver | Review versions, authorize isolated testing of generated fixes, resolve conflicts |
| admin | Manage shared knowledge, see audit, perform staff actions |

Owners cannot approve their own changes. The author of the latest PRD version also cannot approve it. Engineers may add requirements input but cannot resolve conflicts. Read-only sandbox probes run trusted local code with synthetic inputs. Generated fixes run only after an approver authorizes testing. They must first pass a static check (one function, no imports, dunder names or dangerous builtins), then run in a separate `python -I -S` interpreter with an empty environment, a temporary directory, a timeout, pure builtins only and, on Linux, memory, CPU and file-size limits. This reduces risk but is not an OS sandbox. Do not run the fixture mode on a host that holds production data. Treat every document as untrusted. Only submit synthetic cases. Model mode sends claims and retrieved context to configured providers. Failed sign-ins are throttled per account (5) and per client address (20) within 15 minutes and audited. Counters are process local. Behind a proxy the client address comes from X-Forwarded-For, which a client can influence, so the per-account limit is the primary control. Do not expose this prototype publicly without HTTPS from the host and an operational review. Sessions are process local. There is no multi-tenant boundary between staff teams.
