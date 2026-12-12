# Access and boundaries
Run one local worker. Provision accounts with python -m app.security NAME ROLE. Each session expires after one hour or on restart. Passwords use Argon2. The API rechecks role and ownership. Requesters only see their cases. Other roles are trusted staff with organization-wide read access.

| Role | Authority |
|---|---|
| requester | Submit, contribute fields, validate own outcome |
| pm | Edit briefs, reconcile conflicts, manage blockers |
| engineer | Record delivery and blockers |
| approver | Review versions and sandbox strategies, resolve conflicts |
| admin | Manage shared knowledge, see audit, perform staff actions |

Owners cannot approve their own changes. The last brief editor also cannot approve. Sandbox tools run only trusted local code with synthetic inputs. No execution of model source. Treat every document as untrusted. Only submit synthetic cases. Model mode sends claims and retrieved context to configured providers. Do not expose this prototype publicly without login throttling, transport security and operational review. Sessions are process local. There is no multi-tenant boundary between staff teams.
