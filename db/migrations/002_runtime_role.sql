-- Grant the API a server-only role without schema modification privileges.
-- Create the login/password separately through your database administrator.
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='ticket_api') THEN
        CREATE ROLE ticket_api NOLOGIN;
    END IF;
END $$;
GRANT USAGE ON SCHEMA public TO ticket_api;
GRANT SELECT, INSERT, UPDATE, DELETE ON sessions,tickets,analyses,feedback,outcomes,idempotency TO ticket_api;
GRANT SELECT ON evidence_sources,schema_migrations TO ticket_api;
CREATE POLICY api_sessions ON sessions TO ticket_api USING (true) WITH CHECK (true);
CREATE POLICY api_tickets ON tickets TO ticket_api USING (true) WITH CHECK (true);
CREATE POLICY api_analyses ON analyses TO ticket_api USING (true) WITH CHECK (true);
CREATE POLICY api_feedback ON feedback TO ticket_api USING (true) WITH CHECK (true);
CREATE POLICY api_outcomes ON outcomes TO ticket_api USING (true) WITH CHECK (true);
CREATE POLICY api_idempotency ON idempotency TO ticket_api USING (true) WITH CHECK (true);
CREATE POLICY api_evidence ON evidence_sources FOR SELECT TO ticket_api USING (true);
-- These policies trust the server role. API ownership checks enforce demo-session scope.
-- Never grant ticket_api to Supabase anon/authenticated or expose this login to the browser.
ALTER TABLE schema_migrations ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON schema_migrations FROM PUBLIC;
CREATE POLICY api_migrations ON schema_migrations FOR SELECT TO ticket_api USING (true);
DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='anon') THEN
        REVOKE ALL ON schema_migrations FROM anon;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='authenticated') THEN
        REVOKE ALL ON schema_migrations FROM authenticated;
    END IF;
END $$;
