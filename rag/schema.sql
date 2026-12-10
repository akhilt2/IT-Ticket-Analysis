CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS evidence_sources (
    id TEXT PRIMARY KEY,
    payload JSONB NOT NULL,
    embedding VECTOR(1536),
    embedding_model TEXT,
    search_text TSVECTOR GENERATED ALWAYS AS (
        to_tsvector(
            'english',
            COALESCE(payload->>'title', '') || ' ' ||
            COALESCE(payload->>'text', '')
        )
    ) STORED
);

CREATE INDEX IF NOT EXISTS evidence_text
ON evidence_sources USING GIN(search_text);

CREATE INDEX IF NOT EXISTS evidence_vector
ON evidence_sources USING HNSW(embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS evidence_metadata
ON evidence_sources USING GIN(payload jsonb_path_ops);
