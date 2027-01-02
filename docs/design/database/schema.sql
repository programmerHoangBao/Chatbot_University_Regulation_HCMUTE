-- Proposed PostgreSQL schema for design review. Apply to an empty database.
-- The vector dimension matches gemini-embedding-001 with 1,536 outputs.
CREATE EXTENSION IF NOT EXISTS vector;

-- PostgreSQL 17 lacks a native UUIDv7 generator. Keep the RFC variant and
-- 74 random bits from the suffix, replacing the timestamp and version fields.
CREATE FUNCTION new_uuid_v7() RETURNS uuid
LANGUAGE sql VOLATILE AS $$
    SELECT (
        lpad(to_hex(floor(extract(epoch FROM clock_timestamp()) * 1000)::bigint), 12, '0')
        || '7' || substr(replace(gen_random_uuid()::text, '-', ''), 14)
    )::uuid;
$$;

CREATE TABLE embedding_models (
    model_id text PRIMARY KEY,
    dimensions integer NOT NULL CHECK (dimensions = 1536)
);

CREATE TABLE documents (
    document_id uuid PRIMARY KEY DEFAULT new_uuid_v7(),
    title text NOT NULL,
    reference_code text,
    active_version_id uuid,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE document_versions (
    version_id uuid PRIMARY KEY DEFAULT new_uuid_v7(),
    document_id uuid NOT NULL REFERENCES documents(document_id),
    edition_label text,
    content_hash text NOT NULL,
    source_location text NOT NULL,
    state text NOT NULL CHECK (state IN ('staged', 'review', 'failed', 'validated', 'retired')),
    embedding_model_id text REFERENCES embedding_models(model_id),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (document_id, version_id),
    UNIQUE (document_id, content_hash),
    CHECK (state <> 'validated' OR embedding_model_id IS NOT NULL)
);

ALTER TABLE documents ADD CONSTRAINT active_version_belongs_to_document
    FOREIGN KEY (document_id, active_version_id)
    REFERENCES document_versions(document_id, version_id);

CREATE TABLE chunks (
    chunk_id uuid PRIMARY KEY DEFAULT new_uuid_v7(),
    version_id uuid NOT NULL REFERENCES document_versions(version_id),
    ordinal integer NOT NULL CHECK (ordinal > 0),
    content_type text NOT NULL CHECK (content_type IN ('paragraph', 'table', 'formula', 'mixed')),
    content text NOT NULL,
    section_path text NOT NULL,
    token_count integer NOT NULL CHECK (token_count >= 0),
    table_id uuid,
    source_block_ids uuid[] NOT NULL DEFAULT '{}',
    UNIQUE (version_id, ordinal)
);

CREATE TABLE chunk_source_spans (
    chunk_id uuid NOT NULL REFERENCES chunks(chunk_id),
    span_no integer NOT NULL CHECK (span_no > 0),
    section_path text NOT NULL,
    pdf_page integer NOT NULL CHECK (pdf_page > 0),
    line_start integer NOT NULL CHECK (line_start > 0),
    line_end integer NOT NULL CHECK (line_end >= line_start),
    PRIMARY KEY (chunk_id, span_no)
);

CREATE TABLE chunk_embeddings (
    chunk_id uuid NOT NULL REFERENCES chunks(chunk_id),
    model_id text NOT NULL REFERENCES embedding_models(model_id),
    embedding vector(1536) NOT NULL,
    PRIMARY KEY (chunk_id, model_id)
);

CREATE TABLE app_users (
    user_id uuid PRIMARY KEY DEFAULT new_uuid_v7(),
    email text NOT NULL UNIQUE,
    username text NOT NULL,
    avatar_url text,
    user_type text NOT NULL CHECK (user_type IN ('registered', 'administrator')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (updated_at >= created_at)
);

CREATE TABLE chat_sessions (
    session_id uuid PRIMARY KEY DEFAULT new_uuid_v7(),
    user_id uuid REFERENCES app_users(user_id),
    user_type text NOT NULL CHECK (user_type IN ('casual', 'registered', 'administrator')),
    token_allowance integer NOT NULL CHECK (token_allowance > 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK ((user_type = 'casual' AND user_id IS NULL) OR
           (user_type <> 'casual' AND user_id IS NOT NULL))
);

CREATE TABLE messages (
    message_id uuid PRIMARY KEY DEFAULT new_uuid_v7(),
    session_id uuid NOT NULL REFERENCES chat_sessions(session_id),
    sequence_no integer NOT NULL CHECK (sequence_no > 0),
    role text NOT NULL CHECK (role IN ('user', 'assistant')),
    content text NOT NULL,
    state text NOT NULL CHECK (state IN ('complete', 'incomplete', 'insufficient_evidence', 'failed')),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (session_id, sequence_no)
);

CREATE TABLE citations (
    citation_id uuid PRIMARY KEY DEFAULT new_uuid_v7(),
    message_id uuid NOT NULL REFERENCES messages(message_id),
    chunk_id uuid NOT NULL REFERENCES chunks(chunk_id),
    span_no integer,
    label text NOT NULL,
    FOREIGN KEY (chunk_id, span_no) REFERENCES chunk_source_spans(chunk_id, span_no),
    UNIQUE (message_id, label)
);

CREATE TABLE ingestion_runs (
    run_id uuid PRIMARY KEY DEFAULT new_uuid_v7(),
    version_id uuid NOT NULL REFERENCES document_versions(version_id),
    state text NOT NULL CHECK (state IN ('queued', 'running', 'completed', 'failed', 'review')),
    diagnostics jsonb,
    started_at timestamptz,
    finished_at timestamptz,
    CHECK (finished_at IS NULL OR (started_at IS NOT NULL AND finished_at >= started_at))
);

CREATE TABLE usage_events (
    usage_id uuid PRIMARY KEY DEFAULT new_uuid_v7(),
    session_id uuid REFERENCES chat_sessions(session_id),
    run_id uuid REFERENCES ingestion_runs(run_id),
    stage text NOT NULL CHECK (stage IN ('index_embedding', 'query_embedding', 'rewriting', 'generation')),
    model_id text NOT NULL,
    input_tokens integer CHECK (input_tokens >= 0),
    output_tokens integer CHECK (output_tokens >= 0),
    estimated_cost numeric(20, 8) CHECK (estimated_cost >= 0),
    currency text,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    CHECK ((session_id IS NULL) <> (run_id IS NULL)),
    CHECK ((stage = 'index_embedding' AND run_id IS NOT NULL) OR
           (stage <> 'index_embedding' AND session_id IS NOT NULL)),
    CHECK ((estimated_cost IS NULL) = (currency IS NULL))
);

CREATE INDEX chat_sessions_user_created_idx ON chat_sessions(user_id, created_at DESC);
CREATE INDEX citations_chunk_idx ON citations(chunk_id);
CREATE INDEX ingestion_runs_version_idx ON ingestion_runs(version_id);
CREATE INDEX ingestion_runs_state_idx ON ingestion_runs(state);
CREATE INDEX usage_events_session_idx ON usage_events(session_id) WHERE session_id IS NOT NULL;
CREATE INDEX usage_events_run_idx ON usage_events(run_id) WHERE run_id IS NOT NULL;
CREATE INDEX usage_events_recorded_stage_idx ON usage_events(recorded_at, stage);
CREATE INDEX chunk_embeddings_cosine_idx ON chunk_embeddings USING hnsw (embedding vector_cosine_ops);
CREATE INDEX chunk_embeddings_model_idx ON chunk_embeddings(model_id);
