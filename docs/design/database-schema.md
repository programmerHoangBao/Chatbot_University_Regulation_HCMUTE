# Database schema design

## Scope

This proposed PostgreSQL schema supports regulation ingestion, vector retrieval, conversations, citations and usage reporting. It follows the [logical data dictionary](../analysis/data-dictionary.md) and [software architecture](software-architecture.md). The [schema SQL](database/schema.sql) records the proposed tables, constraints and indexes for review. It targets an empty PostgreSQL database with the pgvector extension available and is not a production migration.

## Physical model

New `uuid` primary keys use UUIDv7. When the application already allocated an ID, insert it explicitly and reuse it on retries. Otherwise the PostgreSQL 17 schema supplies a UUIDv7 default using [RFC 9562, section 5.7](https://www.rfc-editor.org/rfc/rfc9562.html#section-5.7). Existing UUIDs and foreign keys keep their values. Ordering within a millisecond is unspecified. Use explicit timestamps, sequence numbers and ordinals for business ordering.

Timestamps use `timestamptz` and text preserves Vietnamese Unicode. Status and type columns use text with allowed-value checks. Nullable values represent missing or inapplicable data. Application writes maintain timestamps and normalize account email before storing it.

| Table | Key and relationships | Purpose |
| --- | --- | --- |
| `documents` | PK `document_id`, optional active version FK | Stable regulation identity and selected version. |
| `document_versions` | PK `version_id`, FK `document_id`, optional embedding model FK | One PDF edition with content fingerprint, source location and processing state. |
| `chunks` | PK `chunk_id`, FK `version_id` | Ordered text blocks with content type, section hierarchy and token count. |
| `chunk_source_spans` | PK `(chunk_id, span_no)`, FK `chunk_id` | Ordered page and line ranges with section paths for each chunk. |
| `embedding_models` | PK `model_id` | Identifies the embedding configuration and its vector dimension. |
| `chunk_embeddings` | PK `(chunk_id, model_id)`, FKs to chunk and model | Stores one vector per chunk and embedding configuration. |
| `app_users` | PK `user_id`, unique email | Registered and administrator profiles with creation and update timestamps. |
| `chat_sessions` | PK `session_id`, optional FK `user_id` | Conversation owner, user type and token allowance. Casual sessions have no account. |
| `messages` | PK `message_id`, FK `session_id` | Ordered user and assistant messages with completion state. |
| `citations` | PK `citation_id`, FKs to message and chunk, optional span | Labels an answer reference and optionally identifies a particular source span. |
| `ingestion_runs` | PK `run_id`, FK `version_id` | Tracks a processing attempt, progress state and diagnostics. |
| `usage_events` | PK `usage_id`, exactly one FK to session or run | Records model stage, token counts, available cost and reporting time. |

The schema uses separate tables for spans and embeddings because a chunk can cross pages and can be embedded with more than one model configuration. Logical dictionary fields `source_spans`, `embedding` and `embedding_model` map to these related records. The `queued` ingestion state supports worker scheduling.

## Document versions and source references

A document has many versions. The pair `(document_id, content_hash)` is unique, so repeated intake of the same PDF reuses its version. The composite active-version foreign key ensures that the selected version belongs to the document. The application must verify that the version is validated before selecting it. A version remains staged or under review until extraction, spans and embeddings have been checked.

Each chunk has a unique ordinal within its version. Its spans record a one-based PDF page and inclusive line start and end, with a section or subsection path. For example, a chunk crossing pages 8 and 9 has two span rows with the same chunk ID and different span numbers. The citation resolves through the chunk to its version and stored PDF. A citation with a span number identifies a specific range within that chunk.

The optional `table_id` and ordered `source_block_ids` retain references from the extraction layout. These identifiers refer to the original document version. Apply the [additive provenance upgrade](database/upgrade-chunk-provenance.sql) before writing to a database initialized from the earlier schema. Existing records keep a null table ID and an empty source block list when that metadata was never saved.

Line numbers must be reproducible for a given version. The convention for PDFs without printed line numbers remains open. Preserve referenced versions and their spans while citations need to resolve. Confirm the retention policy before implementing cleanup.

## Vector storage and retrieval

The proposed baseline uses `vector(1536)` and a cosine HNSW index for `gemini-embedding-001` with 1,536 output dimensions. The model registry enforces the same dimension. Verify the configured model and live output before ingestion.

The [vector store](../../backend/src/hcmute_backend/vector_store.py) writes the chunk, its ordered spans and the vector in one transaction. The version must already belong to the chunk's document. An identical write can be replayed. Conflicting metadata or a different vector for the same chunk and model configuration is rejected.

Use the [baseline SQL](database/schema.sql) for a fresh database. If you already applied the earlier 768-dimensional design schema, run the [dimension upgrade](database/upgrade-embedding-dimensions.sql) with `psql -v ON_ERROR_STOP=1` and the original schema on the search path. The upgrade applies atomically and stops if the model registry contains records. For a populated index, regenerate the embeddings from the source passages in a separate 1,536-dimensional schema, validate retrieval, and then switch to it.

Retrieval selects chunks belonging to each document's active validated version and joins embeddings for that version's selected model. The initial corpus uses one shared embedding configuration across active versions. Embed the query with that configuration, rank by cosine distance and return at most the configured Top-K with the chunk's source spans. When changing models, prepare embeddings for the corpus and switch the selected configuration together after validation. Never compare vectors from different model configurations.

The HNSW index supports approximate ranking. Filters on model and active version can affect the number and quality of results. Compare recall and latency against exact ranking on representative data before choosing index settings. For a small corpus, exact ranking may be sufficient. Validate a complete set of embeddings before switching the selected model or activating a version.

## Keys and indexes

Primary keys identify records and foreign keys preserve their relationships. Unique constraints prevent duplicate document fingerprints, chunk ordinals, message positions and citation labels within their parent records. A composite citation foreign key ensures a selected span belongs to the cited chunk.

The schema adds indexes for session history by user and creation time, citations by chunk, ingestion runs by version and state, and usage by session, run and reporting time. The embedding model index supports model filtering alongside the cosine index. Parent keys covered by the leading columns of unique constraints or primary keys do not need duplicate indexes. Review query plans against representative volumes before adding further indexes.

## Consistency and processing

- Create a staged version and persist ingestion progress. Validate required spans and embeddings for every chunk before changing the active version in one transaction. Keep the previous version available if processing fails.
- Check that a session's user type matches its account when an account is present. Administrator chat policy remains undecided. Allocate message positions consistently within a session.
- Record usage by stage with the session or ingestion run. Missing counts and prices remain null. Calculate monthly reports using a defined UTC month boundary and keep indexing usage separate from chat allowances.
- Coordinate concurrent chat requests when reserving and reconciling session allowances. The exact accounting mechanism remains an implementation decision.
- Check that citations refer to assistant messages and supporting chunks. The schema enforces reference existence and span membership, while this semantic check belongs to the application.

## Validation and open decisions

Before implementation, apply the proposed SQL to a disposable PostgreSQL instance with pgvector available. Exercise duplicate fingerprints, invalid page and line ranges, mismatched citation spans, missing usage owners and vector dimension mismatches. Test version activation and retrieval with staged and validated versions. Compare approximate results with exact Top-K and verify source references against representative PDFs.

Confirm the PostgreSQL and pgvector versions, live model output, PDF line convention, retention policy and expected data volumes. Plan migrations and backups for the selected deployment environment.
