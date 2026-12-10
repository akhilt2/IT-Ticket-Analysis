-- Apply once using a backend-owned database role, never a browser key.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE sessions (
    id text PRIMARY KEY,
    session_id text NOT NULL CHECK (session_id = id),
    payload jsonb NOT NULL CHECK (payload->>'id' = id AND payload->>'session_id' = session_id)
);
CREATE TABLE tickets (
    id text PRIMARY KEY,
    session_id text NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    payload jsonb NOT NULL CHECK (payload->>'id' = id AND payload->>'session_id' = session_id),
    UNIQUE (id, session_id)
);
CREATE TABLE analyses (
    id text PRIMARY KEY,
    session_id text NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    payload jsonb NOT NULL CHECK (payload->>'id' = id AND payload->>'session_id' = session_id),
    ticket_id text GENERATED ALWAYS AS (payload->>'ticket_id') STORED NOT NULL,
    FOREIGN KEY (ticket_id, session_id) REFERENCES tickets(id, session_id) ON DELETE CASCADE,
    UNIQUE (id, session_id, ticket_id)
);
CREATE TABLE feedback (
    id text PRIMARY KEY,
    session_id text NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    payload jsonb NOT NULL CHECK (payload->>'id' = id AND payload->>'session_id' = session_id),
    ticket_id text GENERATED ALWAYS AS (payload->>'ticket_id') STORED NOT NULL,
    analysis_id text GENERATED ALWAYS AS (payload->>'analysis_id') STORED NOT NULL,
    FOREIGN KEY (analysis_id, session_id, ticket_id) REFERENCES analyses(id, session_id, ticket_id) ON DELETE CASCADE
);
CREATE TABLE outcomes (
    id text PRIMARY KEY,
    session_id text NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    payload jsonb NOT NULL CHECK (payload->>'id' = id AND payload->>'session_id' = session_id),
    ticket_id text GENERATED ALWAYS AS (payload->>'ticket_id') STORED NOT NULL,
    FOREIGN KEY (ticket_id, session_id) REFERENCES tickets(id, session_id) ON DELETE CASCADE
);
CREATE TABLE idempotency (
    scope text NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    key text NOT NULL,
    fingerprint text NOT NULL,
    response jsonb NOT NULL,
    PRIMARY KEY (scope, key)
);
CREATE TABLE evidence_sources (
    id text PRIMARY KEY,
    payload jsonb NOT NULL CHECK (payload->>'id' = id),
    embedding vector(1536),
    embedding_model text CHECK (embedding_model IS NULL OR embedding_model = 'text-embedding-3-small'),
    search_text tsvector GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(payload->>'title','') || ' ' || coalesce(payload->>'text',''))
    ) STORED
);
CREATE INDEX tickets_session ON tickets(session_id);
CREATE INDEX analyses_ticket_session ON analyses(ticket_id, session_id);
CREATE INDEX analyses_session ON analyses(session_id);
CREATE INDEX feedback_analysis_session ON feedback(analysis_id, session_id, ticket_id);
CREATE INDEX feedback_session ON feedback(session_id);
CREATE INDEX outcomes_ticket_session ON outcomes(ticket_id, session_id);
CREATE INDEX outcomes_session ON outcomes(session_id);
CREATE INDEX evidence_text ON evidence_sources USING gin(search_text);
CREATE INDEX evidence_vector ON evidence_sources USING hnsw(embedding vector_cosine_ops);
CREATE INDEX evidence_metadata ON evidence_sources USING gin(payload jsonb_path_ops);
-- The FastAPI server owns SQL access. No public/anon/authenticated REST access.
-- RLS intentionally has no permissive browser policies. Owner/backend role is trusted.
ALTER TABLE sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE tickets ENABLE ROW LEVEL SECURITY;
ALTER TABLE analyses ENABLE ROW LEVEL SECURITY;
ALTER TABLE feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE outcomes ENABLE ROW LEVEL SECURITY;
ALTER TABLE idempotency ENABLE ROW LEVEL SECURITY;
ALTER TABLE evidence_sources ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON sessions,tickets,analyses,feedback,outcomes,idempotency,evidence_sources FROM PUBLIC;
DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='anon') THEN
        REVOKE ALL ON sessions,tickets,analyses,feedback,outcomes,idempotency,evidence_sources FROM anon;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='authenticated') THEN
        REVOKE ALL ON sessions,tickets,analyses,feedback,outcomes,idempotency,evidence_sources FROM authenticated;
    END IF;
END $$;
