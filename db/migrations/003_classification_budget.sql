-- Shared daily token reservations; failures intentionally retain their reservation.
CREATE TABLE classification_budgets (
    day date PRIMARY KEY,
    reserved_tokens bigint NOT NULL CHECK (reserved_tokens > 0)
);
ALTER TABLE classification_budgets ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON classification_budgets FROM PUBLIC;
GRANT SELECT, INSERT, UPDATE ON classification_budgets TO ticket_api;
CREATE POLICY api_classification_budget ON classification_budgets TO ticket_api USING (true) WITH CHECK (true);
DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='anon') THEN
        REVOKE ALL ON classification_budgets FROM anon;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='authenticated') THEN
        REVOKE ALL ON classification_budgets FROM authenticated;
    END IF;
END $$;
