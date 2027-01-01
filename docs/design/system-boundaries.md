# System boundaries and first question flow

## Boundary

The HCMUTE University Regulations Chatbot accepts Vietnamese questions and returns answers grounded in supplied official regulation PDFs. Users can inspect the cited version, section, PDF page and line span. The system also prepares the document index, retains registered conversation history, tracks session usage and reports monthly usage to administrators.

The initial scope excludes issuing regulations, making binding academic decisions, searching external websites, other universities and languages, native mobile apps and university system integrations. University officials remain the authority for interpreting regulations. The project operator supplies PDFs and reviews ingestion issues. Administrator chat behavior and its allowance remain undecided.

See the [scope](../requirements/brd-system-scope.md), [architecture](software-architecture.md), [functional SRS](../requirements/srs-functional-requirements.md) and [use cases](../requirements/use-case-specifications.md). This is a proposed design boundary. The interfaces describe planned behavior.

## Components and interfaces

| Component | Responsibility | Input and output |
| --- | --- | --- |
| React interface | Present chat, citations, account and history views, allowance and monthly usage. | Sends questions and view requests to FastAPI. Receives response events, profile, history and usage data. |
| FastAPI application | Validate requests and coordinate application services. | Exposes the [API contract](api-contract.md) under `/api/v1`. Chat returns a stream of events or a request error. |
| Account and session service | Maintain profiles, create casual or registered sessions and load ordered history. | Exchanges account and session references, messages and allowance summaries with the API and database. |
| Chat orchestration | Prepare a standalone query, retrieve passages, assess evidence, generate an answer and resolve citations. | Takes a session and question. Returns text fragments, citations, terminal state and available usage. |
| Retrieval | Rank chunks from active validated document versions using the query vector and configured Top-K. | Takes a vector and model identity. Returns ranked chunk text, scores and source spans. |
| Model adapter and external model service | Request embeddings, optional query rewriting and answer generation. Gemini is the proposed provider. | Takes text or labeled passages and configuration. Returns vectors or text fragments, available token counts and processing failures. |
| PostgreSQL and vector store | Persist structured records, embeddings and usage events. | Stores and queries the records in the [schema](database-schema.md), including document versions, spans, sessions, messages and citations. |
| Ingestion worker and document storage | Extract supplied PDFs, preserve layout and source references, chunk and embed content, and activate validated versions. | Receives document identity and PDF content through the ingestion entry point. Stores the PDF and processing progress, and returns review or completion state. |
| Usage reporting | Aggregate recorded stage usage and available cost estimates by month. | Takes a reporting month and returns stage totals, estimates or an empty or unavailable state. |
| Offline evaluation runner | Compare retrieval and answers with labeled examples. | Takes a versioned dataset and configuration. Produces ranking, answer and citation support results. |

The API services may share one application process initially. Ingestion runs separately from interactive requests. The external model service receives the text needed for the requested model stage. PDF storage must remain available to the API when a citation is opened. Evaluation uses the same chat and retrieval responsibilities with labeled inputs.

## Entry points

| Caller | Interface | Result |
| --- | --- | --- |
| Casual or registered user | `POST /sessions`, then `POST /sessions/{session_id}/chat` | A session reference followed by answer events or a clear limit, failure or insufficient-evidence state. |
| Registered user | `GET /sessions` and `GET /sessions/{session_id}/messages` | Paginated saved sessions and ordered messages with citations. |
| User checking a citation | `GET /documents/{document_id}/versions/{version_id}/pdf` | The PDF version referenced by the citation. |
| Administrator | `GET /admin/usage?month=YYYY-MM` | Monthly stage totals and available estimated costs. |
| Project operator | `POST /documents`, `POST /ingestion-runs`, `GET /ingestion-runs/{run_id}` | Document identity, ingestion progress and review or completion state. |

All paths are relative to `/api/v1`. The account entry points and response schemas are defined in the API contract. The backend validates [per-stage model settings](../../backend/README.md#application-settings) at startup. Production model choices, hosting, retention and the account confirmation method remain open decisions.

## First end-to-end question

The example question “Điều kiện dự thi là gì?” illustrates the flow. It makes no claim about the actual regulation. The normal path assumes an active validated index, configured models for the required stages and an available session allowance.

```mermaid
sequenceDiagram
    actor User
    participant UI as React interface
    participant API as FastAPI and chat service
    participant DB as PostgreSQL and vector store
    participant Model as Model adapter
    User->>UI: Submit question
    UI->>API: Create session if needed and submit question
    API->>DB: Load session, history and usage
    DB-->>API: Session context
    opt Follow-up needs rewriting
        API->>Model: Prepare standalone query
        Model-->>API: Query or fallback indication
    end
    API->>Model: Embed query
    Model-->>API: Query vector and available usage
    API->>DB: Retrieve Top-K active chunks
    DB-->>API: Ranked passages and source spans
    alt Evidence sufficient
        API->>Model: Generate from labeled passages
        Model-->>API: Answer fragments
        API-->>UI: Stream fragments and citations
    else Evidence insufficient
        API-->>UI: Explain evidence limitation
    end
    API->>DB: Save response state, citations and usage
    API-->>UI: Terminal state and allowance
```

Before model work, the service checks the session allowance. An exhausted session receives a limit response. An unusable rewrite falls back to the original question. Retrieval or provider failure produces a failure state, and an interrupted stream remains incomplete. Record available usage in each case. Opening a citation uses its document and version references to locate the PDF and passage.

The [lookup workflow](../analysis/regulation-lookup-workflow.md) describes the step inputs and alternatives. The [ingestion workflow](../analysis/document-processing-workflow.md) describes how a validated index is prepared before the first question.
