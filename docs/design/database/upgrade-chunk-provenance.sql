-- Apply with the existing application schema on the search path.
BEGIN;

ALTER TABLE chunks
    ADD COLUMN IF NOT EXISTS table_id uuid,
    ADD COLUMN IF NOT EXISTS source_block_ids uuid[] NOT NULL DEFAULT '{}';

COMMIT;
