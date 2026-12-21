# Entity relationship diagram

## Physical model

This ERD represents the proposed PostgreSQL tables in the [database schema](database-schema.md) and [schema SQL](database/schema.sql). It expands the [logical data dictionary](../analysis/data-dictionary.md) into physical records. Names and keys match the SQL. The diagram shows relationships, including optional references and the document's active version.

```mermaid
erDiagram
    DOCUMENTS {
        uuid document_id PK
        text title
        text reference_code
        uuid active_version_id FK
        timestamptz created_at
    }
    DOCUMENT_VERSIONS {
        uuid version_id PK
        uuid document_id FK
        text edition_label
        text content_hash
        text source_location
        text state
        text embedding_model_id FK
        timestamptz created_at
    }
    CHUNKS {
        uuid chunk_id PK
        uuid version_id FK
        integer ordinal
        text content_type
        text content
        text section_path
        integer token_count
    }
    CHUNK_SOURCE_SPANS {
        uuid chunk_id PK, FK
        integer span_no PK
        text section_path
        integer pdf_page
        integer line_start
        integer line_end
    }
    EMBEDDING_MODELS {
        text model_id PK
        integer dimensions
    }
    CHUNK_EMBEDDINGS {
        uuid chunk_id PK, FK
        text model_id PK, FK
        vector embedding
    }
    APP_USERS {
        uuid user_id PK
        text email
        text username
        text avatar_url
        text user_type
        timestamptz created_at
        timestamptz updated_at
    }
    CHAT_SESSIONS {
        uuid session_id PK
        uuid user_id FK
        text user_type
        integer token_allowance
        timestamptz created_at
    }
    MESSAGES {
        uuid message_id PK
        uuid session_id FK
        integer sequence_no
        text role
        text content
        text state
        timestamptz created_at
    }
    CITATIONS {
        uuid citation_id PK
        uuid message_id FK
        uuid chunk_id FK
        integer span_no FK
        text label
    }
    INGESTION_RUNS {
        uuid run_id PK
        uuid version_id FK
        text state
        jsonb diagnostics
        timestamptz started_at
        timestamptz finished_at
    }
    USAGE_EVENTS {
        uuid usage_id PK
        uuid session_id FK
        uuid run_id FK
        text stage
        text model_id
        integer input_tokens
        integer output_tokens
        numeric estimated_cost
        text currency
        timestamptz recorded_at
    }

    DOCUMENTS ||..o{ DOCUMENT_VERSIONS : has_versions
    DOCUMENTS o|..o| DOCUMENT_VERSIONS : selects_active
    EMBEDDING_MODELS o|..o{ DOCUMENT_VERSIONS : selected_for
    DOCUMENT_VERSIONS ||..o{ CHUNKS : contains
    CHUNKS ||--o{ CHUNK_SOURCE_SPANS : locates
    CHUNKS ||--o{ CHUNK_EMBEDDINGS : embedded_as
    EMBEDDING_MODELS ||--o{ CHUNK_EMBEDDINGS : defines
    APP_USERS o|..o{ CHAT_SESSIONS : owns
    CHAT_SESSIONS ||..o{ MESSAGES : orders
    MESSAGES ||..o{ CITATIONS : includes
    CHUNKS ||..o{ CITATIONS : supports
    CHUNK_SOURCE_SPANS o|..o{ CITATIONS : identifies
    DOCUMENT_VERSIONS ||..o{ INGESTION_RUNS : processed_in
    CHAT_SESSIONS o|..o{ USAGE_EVENTS : records_chat_usage
    INGESTION_RUNS o|..o{ USAGE_EVENTS : records_index_usage
```

## Reading the relationships

`PK` marks a primary key and `FK` a foreign key. A pair of key fields forms a composite key where specified below. `||` means exactly one, `o|` zero or one and `o{` zero or many. Solid lines show identifying relationships and dotted lines show non-identifying relationships.

- A document can have many versions and select at most one active version. The SQL composite foreign key `(document_id, active_version_id)` requires the active version to belong to the same document. The application checks that the selected version is validated.
- A version contains chunks and can have multiple ingestion runs. Each chunk has ordered spans identified by `(chunk_id, span_no)`. The page and inclusive line range locate the passage within the version's PDF. The application checks that every activated chunk has usable spans.
- A chunk can have embeddings for multiple model configurations. `(chunk_id, model_id)` identifies each vector. The version's optional model reference selects the configuration used for retrieval. The proposed vector dimension is 768.
- An account can own many sessions. A casual session has no account. A session contains ordered messages, with `(session_id, sequence_no)` unique. Administrator chat policy remains open.
- A message can have many citations. Each citation references one chunk and may identify a specific span through `(chunk_id, span_no)`. The application checks that citations support an assistant answer.
- A usage event belongs to exactly one session or ingestion run. The SQL check connects indexing events to runs and chat events to sessions. Token counts and costs can be absent when unavailable.

## Reconciliation with the schema

The diagram includes all 12 tables. The SQL defines column nullability, allowed values, uniqueness, indexes and the exact composite foreign keys. `vector` in the diagram represents `vector(768)` in SQL. The embedding dimension and provider configuration remain proposed choices. Review both files together whenever the schema changes.
