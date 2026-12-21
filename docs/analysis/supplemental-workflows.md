# Supplemental analysis workflows

These proposed flows complete the user and operational paths identified during [requirements traceability](requirements-traceability.md). They complement the [chat](regulation-lookup-workflow.md) and [document processing](document-processing-workflow.md) workflows. Data names follow the [data dictionary](data-dictionary.md).

## Account, profile and conversation history

This flow covers UC-002, UC-003, UC-005 and UC-007. Registration creates a User record. A casual session has no User record. The handling of an existing casual conversation after registration remains open.

```mermaid
flowchart TD
    A[Open account or history interface] --> B{Choose action}
    B -->|Register| C[Enter email and profile details]
    C --> D{Valid and unique email}
    D -->|No| E[Show field or duplicate message]
    E --> C
    D -->|Yes| F[Create User with timestamps]
    F --> G[Confirm registration and offer login]
    B -->|Login| H[Submit login information]
    G --> H
    H --> I{Login succeeds}
    I -->|No| J[Show failure and retry option]
    J --> H
    I -->|Yes| K[Open registered navigation]
    K --> L{Choose view}
    L -->|Profile| M[Load and edit User details]
    M --> N{Valid and saved}
    N -->|No| O[Show validation or save error]
    O --> M
    N -->|Yes| P[Update timestamp and display profile]
    L -->|History| Q[List user sessions]
    Q --> R{Sessions available}
    R -->|No| S[Show empty state and start chat option]
    R -->|Yes| T[Load selected session messages in order]
    T --> U{Load succeeds}
    U -->|No| V[Show error and retry option]
    V --> T
    U -->|Yes| W[Display messages and citations]
    W --> X[Open source or continue chat]
    L -->|Chat| X
```

Account creation failure returns an error and leaves registration unconfirmed. History continuation enters the [regulation lookup workflow](regulation-lookup-workflow.md), including the session allowance check.

## Monthly usage review

This flow covers UC-006 and FR-026 through FR-028. Usage events distinguish indexing from query embedding, rewriting and generation. Missing counts or rates make the affected cost unavailable.

```mermaid
flowchart TD
    A[Administrator selects month] --> B[Load Usage events for month]
    B --> C{Load succeeds}
    C -->|No| D[Show error and retry option]
    D --> B
    C -->|Yes| E{Events present}
    E -->|No| F[Show empty month]
    E -->|Yes| G[Aggregate tokens by stage and model]
    G --> H[Calculate available costs from configured rates]
    H --> I[Display stage totals and unavailable estimates]
    F --> J[Select another month]
    I --> J
    J --> B
```

## Evaluation run

This internal flow covers FR-031 and FR-032. Evaluation datasets and reports are analysis artifacts whose physical storage is still to be designed.

```mermaid
flowchart TD
    A[Select labeled questions and document version] --> B[Run retrieval for configured Top-K]
    B --> C[Compare ranked chunks with relevant passages]
    C --> D[Generate answers with citations]
    D --> E[Assess accuracy faithfulness and citation support]
    E --> F[Record metrics failures and configuration]
    F --> G[Review report and compare settings]
```

Record provider limits, unavailable usage and interrupted requests with the run results. Use configured input and output limits and eligible prompt caching when supported. Keep simulated and live-provider measurements separate.
