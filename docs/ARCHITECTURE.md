# IntelliResolve architecture
## System
```mermaid
flowchart LR
 User --> Streamlit --> FastAPI --> Storage
 FastAPI --> Agent --> Sandbox
```
## Components
```mermaid
flowchart TD
 API --> Authorization --> Workflow
 Workflow --> Provider
 Workflow --> Repository
 Workflow --> Tools
```
## Data flow
```mermaid
sequenceDiagram
 UI->>API: Message
 API->>Store: Persist input
 API->>Agent: Context
 Agent->>Store: Decision and evidence
 API->>UI: Next step
```
## Workflow
```mermaid
flowchart LR
 Gather --> Classify --> Investigate --> Validate
 Classify --> Draft --> Approval --> Ticket --> Validate
 Validate --> Close
 Validate --> Gather
```
## Relationships
```mermaid
erDiagram
 USER ||--o{ CONVERSATION : owns
 CONVERSATION ||--o{ MESSAGE : contains
 CONVERSATION ||--o{ ISSUE : tracks
 ISSUE ||--o{ APPROVAL : requires
 ISSUE ||--o{ EVIDENCE : cites
```
## Delivery
```mermaid
flowchart LR
 Push --> Lint --> Tests --> Scan --> Report
 Report -.opt-in.-> Deploy --> Smoke
```

## Runtime boundaries

FastAPI owns storage and credentials. Streamlit submits authenticated actions and displays scoped records. A conversation and its workflow share an ID. Records use a kind and key with a parent lookup index. A workflow snapshot carries the current decision while messages, PRD versions, evidence and audit records retain history. Each PRD version stores sections of items labelled stated (verbatim, with author), proposed (agent) or agreed (approved or resolved), plus open and resolved conflicts. A process-local lock serializes mutations. Multiple workers would require distributed coordination and shared sessions.

The LangGraph decision node accepts validated model output or explicit offline rules. A second node saves a question, prepares discovery notes, defers unavailable inference or routes to an approved read tool. The application stops at review boundaries. Independent actions check roles, current state and the relevant reference. Tool inputs never select filesystem paths or executable commands.

Retrieval selects current shared and owner-scoped records. Optional normalized MiniLM vectors are ranked by FAISS, with lexical overlap as a fallback. The model receives a bounded selection of sources as untrusted text. Confirmations and disputes update future context.

Investigation proposes a generated replacement for the defective function in sandbox/ledger.py (app/repair.py): a configured model writes it, or an offline search rewrites the function's syntax tree from evidence-backed hypotheses. After an approver authorizes isolated testing, each candidate passes a static check and runs in a separate `python -I -S` process with an empty environment, a temporary directory, a timeout and only pure builtins, against the reported reproduction and the trusted cases in sandbox/acceptance.json. A failure feeds the failing cases back into the next hypothesis, up to MAX_PATCH_ATTEMPTS. A failure that depends on an undocumented business rule stops the search and escalates with a question. The original source is never modified locally. A product revision retains prior versions and requires an independent decision before ticket creation. An administrator can explicitly publish eligible changes to a separate sandbox. A failed remote operation can require manual reconciliation.

APScheduler checks stale work on startup and every 30 minutes. Request correlation joins API events to local logs. Store.audit records transitions independently of the rotating logs. Hosted mode requires durable external storage. See DEPLOYMENT.md and SECURITY.md.
