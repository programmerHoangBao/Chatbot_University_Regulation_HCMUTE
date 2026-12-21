# System sequence diagrams

These proposed sequences describe the HCMUTE University Regulations Chatbot's chat and document ingestion workflows. They follow the [use cases](../requirements/use-case-specifications.md) and [functional requirements](../requirements/srs-functional-requirements.md). Component names describe responsibilities that can be mapped to the final architecture.

## Chat request

The same flow serves casual and registered users. The session determines the allowance and available history. References travel with retrieved passages so the interface can link claims to the source.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Chat interface
    participant API as Backend API
    participant RAG as RAG service
    participant Model as Model provider
    participant DB as Database and vector store
    User->>UI: Submit question
    UI->>API: Send question and session reference
    API->>RAG: Process chat request
    RAG->>DB: Load session history and usage
    DB-->>RAG: History and token totals
    alt Session allowance exhausted
        RAG-->>API: Return allowance message
        API-->>UI: Display exhausted state
    else Allowance available
        opt Follow-up needs context
            RAG->>Model: Rewrite question using relevant history
            Model-->>RAG: Standalone query or failure
            Note over RAG: Use original question if rewriting fails
        end
        RAG->>Model: Embed standalone query
        Model-->>RAG: Query vector and available usage
        RAG->>DB: Search for top K passages
        DB-->>RAG: Ranked passages and source references
        alt Evidence insufficient
            RAG->>DB: Save question, response state and available usage
            RAG-->>API: Return insufficient-evidence message
            API-->>UI: Display limitation and remaining allowance
        else Evidence sufficient
            RAG->>Model: Generate answer from passages and references
            loop While answer streams
                Model-->>RAG: Answer text
                RAG-->>API: Stream answer text
                API-->>UI: Display text incrementally
            end
            alt Generation completes
                Model-->>RAG: Completion and available usage
                RAG->>DB: Save answer, citations and usage
                RAG-->>API: Completion, citations and remaining allowance
                API-->>UI: Display citations and completion
            else Generation interrupted
                RAG->>DB: Save incomplete state and available usage
                RAG-->>API: Report incomplete response
                API-->>UI: Display interruption and retry option
            end
        end
    end
```

Casual sessions have a 10,000-token allowance and registered sessions have a 50,000-token allowance. The sequence abstracts the quota reservation mechanism and provider-specific streaming protocol. An unavailable usage value remains unknown until reconciled.

## Document ingestion

An ingestion run processes a supplied regulation PDF. Source spans remain attached to chunks through embedding and storage. A failed run leaves the previously active document version available.

```mermaid
sequenceDiagram
    autonumber
    actor Operator
    participant API as Ingestion entry point
    participant Ingest as Ingestion service
    participant PDF as PDF extraction service
    participant Model as Embedding provider
    participant DB as Database and vector store
    Operator->>API: Submit regulation PDF and version
    API->>Ingest: Start ingestion run
    Ingest->>DB: Check document identity and content fingerprint
    DB-->>Ingest: Existing version and processing state
    alt Content already indexed
        Ingest-->>API: Return existing index reference
        API-->>Operator: Report unchanged document
    else New or revised content
        Ingest->>PDF: Extract ordered content and source locations
        PDF-->>Ingest: Paragraphs, tables, formulas and page references
        alt Extraction incomplete or unreadable
            Ingest->>DB: Record page diagnostics and run state
            Ingest-->>API: Report items requiring review
            API-->>Operator: Display review details
        else Extraction usable
            Note over Ingest: Chunk content with section, page and line spans
            Ingest->>DB: Record staged version and chunk identities
            loop For each unprocessed chunk batch
                Ingest->>Model: Generate embeddings
                Model-->>Ingest: Vectors and available usage or error
                alt Embeddings available
                    Ingest->>DB: Store vectors, source metadata and usage
                else Batch failed
                    Ingest->>DB: Record failed batch and run progress
                end
            end
            Ingest->>DB: Check staged version completeness
            DB-->>Ingest: Validation result
            alt All chunks validated
                Ingest->>DB: Activate indexed version
                Ingest-->>API: Report successful indexing
            else Incomplete version
                Ingest-->>API: Report failed items and resume reference
            end
            API-->>Operator: Display run result
        end
    end
```

The entry point may be an administrative command or API endpoint. The final deployment design will determine which interface is exposed. Repeated runs reuse unchanged content and can resume failed batches.
