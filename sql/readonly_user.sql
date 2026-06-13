-- Creates read-only user on target database for SQL executor execution safety
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'query_agent_readonly') THEN
        CREATE ROLE query_agent_readonly WITH LOGIN PASSWORD 'agent_readonly_pass';
    END IF;
END
$$;

GRANT CONNECT ON DATABASE financial_db TO query_agent_readonly;
GRANT USAGE ON SCHEMA public TO query_agent_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO query_agent_readonly;

ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO query_agent_readonly;
