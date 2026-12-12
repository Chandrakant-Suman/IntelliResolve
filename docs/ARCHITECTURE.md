# Target architecture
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
 Report -.planned.-> Deploy --> Smoke
```
