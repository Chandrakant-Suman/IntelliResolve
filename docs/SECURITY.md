# Access and boundaries
Run one local worker. Provision accounts with python -m app.security NAME ROLE. Each session expires after one hour or on restart. Passwords use Argon2. The API rechecks role and ownership. Requesters only see their cases. Other roles are trusted staff with organization-wide read access.

| Role | Authority |
|---|---|
| requester | Submit, add free-text requirements input, validate own outcome |
| pm | Add requirements input, resolve conflicts, manage blockers |
| engineer | Record delivery and blockers |
| approver | Review versions and sandbox strategies, resolve conflicts |
| admin | Manage shared knowledge, see audit, perform staff actions |

Owners cannot approve their own changes. The author of the latest PRD version also cannot approve it. Engineers may add requirements input but cannot resolve conflicts. Sandbox tools run only trusted local code with synthetic inputs. No execution of model source. Treat every document as untrusted. Only submit synthetic cases. Model mode sends claims and retrieved context to configured providers. Failed sign-ins are throttled per account (5) and per client address (20) within 15 minutes and audited. Counters are process local. Behind a proxy the client address comes from X-Forwarded-For, which a client can influence, so the per-account limit is the primary control. Do not expose this prototype publicly without HTTPS from the host and an operational review. Sessions are process local. There is no multi-tenant boundary between staff teams.
