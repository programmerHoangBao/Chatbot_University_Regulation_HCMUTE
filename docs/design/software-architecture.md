# Software Architecture Document

## Purpose and scope

This proposed architecture describes the HCMUTE University Regulations Chatbot. It supports Vietnamese regulation questions grounded in supplied official PDFs, source citations, conversation history, session allowances and monthly usage reporting. It also covers document ingestion and offline evaluation.

The design follows the [system scope](../requirements/brd-system-scope.md), [functional SRS](../requirements/srs-functional-requirements.md), [quality SRS](../requirements/srs-quality-requirements.md) and [analysis traceability](../analysis/requirements-traceability.md). The [data dictionary](../analysis/data-dictionary.md) defines the logical records. This is a design baseline for implementation and review. Hosting and provider settings remain subject to confirmation.

## Architectural goals and constraints

- Ground answers in the active, validated regulation index and retain source locations through retrieval and generation.
- Serve casual users without accounts, registered users with conversation history and administrators with monthly usage views. Administrator chat and its allowance remain undecided.
- Use a React interface, FastAPI backend and PostgreSQL with vector support as specified in the scope. Gemini is the proposed model provider, subject to account availability and configuration.
- Track model usage by stage and distinguish indexing from chat. Enforce the proposed 10,000-token casual and 50,000-token registered session allowances.
- Keep PDF processing recoverable and prevent incomplete versions from becoming the active retrieval corpus.
- Measure the proposed latency, concurrency, reliability and citation targets in the quality SRS under a documented workload.

## Component view

```mermaid
flowchart LR
    User[Casual or registered user] --> UI[React interface]
    Admin[Administrator] --> UI
    UI --> API[FastAPI application]
    API --> Account[Account and session service]
    API --> RAG[Chat orchestration]
    API --> Reporting[Usage reporting]
    Account --> DB[(PostgreSQL and vector store)]
    RAG --> DB
    Reporting --> DB
    RAG --> Models[Model adapter]
    Models --> Provider[Gemini model service]
    Operator[Project operator] --> Intake[Ingestion entry point]
    Intake --> Jobs[Ingestion worker]
    Jobs --> Extract[PDF extraction and chunking]
    Jobs --> Models
    Jobs --> DB
    Intake --> DB
    Eval[Offline evaluation runner] --> RAG
```

The boxes identify logical responsibilities. The API services can share one Python application initially. The ingestion worker runs separately so long PDF jobs do not occupy chat request processing. The evaluation runner uses the same retrieval and generation logic with labeled inputs.

| Component | Responsibility and output |
| --- | --- |
| React interface | Present Vietnamese chat, streamed text, citations, allowance, account and history views, and monthly usage states. |
| FastAPI application | Accept requests, validate input and coordinate responses, including streamed chat events and completion or failure states. |
| Account and session service | Manage account profiles, signed-in sessions and conversation ownership. Create casual sessions without an account and load ordered history for registered users. |
| Chat orchestration | Prepare contextual queries, retrieve ranked passages, assess evidence, generate answers, resolve citations and record response state. |
| Model adapter | Provide embedding, rewriting and generation operations with configured model IDs, limits, usage reporting and optional prompt caching where supported. |
| Ingestion worker | Process staged PDF versions, preserve source spans, validate chunks, generate embeddings and activate only validated versions. Record progress and failures for resumption. |
| PostgreSQL and vector store | Persist documents, versions, chunks, vectors, users, sessions, messages, citations, ingestion runs and usage events. Retrieve vectors from active versions. |
| Usage reporting | Aggregate stage events by month and calculate available cost estimates using configured rates. Show missing data explicitly. |
| Evaluation runner | Compare ranked passages and generated answers with labeled questions, then record metrics, citation support and run configuration. |

## Runtime data flows

### Chat

```mermaid
sequenceDiagram
    participant UI as React interface
    participant API as FastAPI and chat service
    participant DB as PostgreSQL
    participant M as Model adapter
    UI->>API: Submit question and session reference
    API->>DB: Load session, history and usage
    DB-->>API: Session context
    alt Allowance exhausted
        API-->>UI: Return limit state
    else Allowance available
        opt Context needed
            API->>M: Rewrite follow-up
            M-->>API: Query or fallback indication
        end
        API->>M: Embed query
        M-->>API: Vector and available usage
        API->>DB: Retrieve top ranked active chunks
        DB-->>API: Passages and source spans
        alt Evidence sufficient
            API->>M: Generate from labeled passages
            M-->>API: Answer fragments
            API-->>UI: Stream answer fragments
            M-->>API: Completion and available usage
        else Evidence insufficient
            API-->>UI: Explain evidence limitation
        end
        API->>DB: Save response state, citations and usage
        API-->>UI: Send final state and remaining allowance
    end
```

Use the original question if rewriting is unusable. On retrieval or provider failure, record the failed stage and available usage. Mark interrupted responses incomplete and give the interface a retry option. Session allowance accounting must handle concurrent requests without exceeding the configured limit. The exact reservation and reconciliation mechanism remains an implementation decision.

### Document ingestion

```mermaid
flowchart TD
    A[Receive PDF and document identity] --> B[Compare content fingerprint]
    B -->|Unchanged| C[Reuse validated version]
    B -->|New or revised| D[Stage version and extract ordered blocks]
    D --> E{Source spans and content usable}
    E -->|No| F[Record review issues]
    E -->|Yes| G[Chunk and validate source metadata]
    G --> H[Embed and store batches]
    H --> I{Index complete and valid}
    I -->|No| J[Record failed items for resumption]
    I -->|Yes| K[Activate validated version]
```

The worker retains page, line and section references with each chunk. Previously validated versions remain available while a revision is staged or reviewed. Repeated processing reuses unchanged content and completed batches. Scanned or ambiguous pages require review or an agreed text recognition process.

### Reporting and evaluation

The reporting service reads usage events for the selected month and aggregates input and output counts by stage and model. It returns an empty state for a month without events and marks costs unavailable when counts or rates are missing. Indexing usage contributes to monthly costs without consuming a chat allowance.

The evaluation runner loads labeled questions and relevant passages for a document version. It records retrieval ranking metrics, answer faithfulness and citation support with model and Top-K settings. Evaluation reports distinguish simulated and live provider runs.

## Deployment topology

```mermaid
flowchart TB
    Browser[User browser] --> Web[React static application]
    Web --> API[FastAPI application process]
    API --> PG[(PostgreSQL with vector extension)]
    Worker[Ingestion worker process] --> PG
    API --> Gemini[Gemini model API]
    Worker --> Gemini
    Worker --> PDFs[Document storage]
    API --> PDFs
    Eval[Evaluation runner] --> PG
    Eval --> Gemini
```

For local development, run the interface, API, worker and PostgreSQL as separate processes or containers. Store supplied PDFs in a configured local document directory. For production, deploy the static interface and API alongside a separately scheduled worker, persistent PostgreSQL and persistent document storage. Choose the hosting provider, resource sizes and backup procedures during deployment design. The API needs access to stored PDFs to resolve citations.

The [backend settings](../../backend/README.md#application-settings) accept a separate provider type, model ID and optional API key for embedding, query rewriting and answer generation. Token limits, request limits, output caps, pricing and caching support are environment-specific settings. Confirm provider availability and rates before deployment. Monitor request latency, failed stages, ingestion progress and stage-level usage. Retain enough operational context to investigate failures without recording unnecessary conversation content.

## Architecture decisions

| Decision | Rationale and tradeoff | Status |
| --- | --- | --- |
| Use React with FastAPI | Supports the specified interface and streaming API. Separate interface and API deployment requires coordinated contract changes. | Proposed baseline |
| Use PostgreSQL with vector support | Keeps structured records and vector retrieval together. Benchmark retrieval and index settings against the actual corpus. | Proposed baseline |
| Separate ingestion from chat processing | Long PDF jobs can be resumed independently of interactive requests. A worker needs persisted progress and a way to claim pending work. | Proposed baseline |
| Use a model adapter | Centralizes model configuration, usage and provider limits. Provider-specific capabilities remain visible through the adapter. | Proposed baseline |
| Activate only validated document versions | Preserves a usable index when extraction or embedding fails. Requires staged versions and retained source references. | Proposed baseline |
| Stream answer fragments with a terminal state | Gives users early feedback and identifies interrupted responses. The interface must reconcile final citations and usage with streamed text. | Proposed baseline |
| Record stage usage events | Supports session accounting and monthly cost reporting. Missing provider counts must remain distinguishable from zero. | Proposed baseline |

## Data and interface boundaries

The [data dictionary](../analysis/data-dictionary.md) defines record identities, relationships and source spans. Document versions own chunks, messages belong to sessions and citations link assistant messages to supporting chunks. Usage events belong to either a chat session or an ingestion run.

The API boundary exchanges session references, questions, response state, citations and usage summaries. Account, history and monthly reporting views use the corresponding service outputs. The detailed endpoint schemas and streaming event format belong in the API specification. The database design will refine physical types, indexes and constraints.

## Verification and open decisions

| Area | Verification approach |
| --- | --- |
| Retrieval and citations | Compare ranked chunks with labeled passages and resolve sampled citations to their PDF version, section, page and line span. |
| Performance | Measure first fragment and completion latency with the SRS workload. Test 10 concurrent sessions using a simulated provider and measure live provider behavior separately. |
| Recovery | Interrupt ingestion and streaming. Check that validated versions remain active, chunks are not duplicated and incomplete messages are visible. |
| Usage | Reconcile event totals with session allowances and monthly reports, including missing counts and interrupted requests. |
| Interface | Review Vietnamese labels and loading, empty and error states. Check keyboard navigation and source lookup usability. |

Confirm the initial corpus and revision policy, PDF line numbering, retention of conversations and cited versions, administrator chat policy, production hosting, provider configuration and acceptance thresholds. Record approved decisions before treating this proposed architecture as final.
