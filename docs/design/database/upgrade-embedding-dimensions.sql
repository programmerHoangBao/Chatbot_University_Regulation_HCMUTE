-- Upgrade an earlier copy of the design schema in its original search path.
BEGIN;

LOCK TABLE embedding_models, chunk_embeddings IN ACCESS EXCLUSIVE MODE;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM embedding_models) THEN
        RAISE EXCEPTION 'Embedding model records already exist'
            USING HINT = 'Use a separate 1536-dimensional schema and regenerate embeddings from the source passages before switching retrieval.';
    END IF;
END;
$$;

ALTER TABLE embedding_models
    DROP CONSTRAINT embedding_models_dimensions_check,
    ADD CONSTRAINT embedding_models_dimensions_check CHECK (dimensions = 1536);

ALTER TABLE chunk_embeddings
    ALTER COLUMN embedding TYPE vector(1536);

COMMIT;
