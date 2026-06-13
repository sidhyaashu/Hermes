CREATE EXTENSION IF NOT EXISTS vector;

-- Table catalog to hold high-level table descriptions
CREATE TABLE IF NOT EXISTS agent_table_catalog (
    id SERIAL PRIMARY KEY,
    db_name TEXT NOT NULL,
    schema_name TEXT NOT NULL,
    table_name TEXT NOT NULL,
    business_purpose TEXT,
    financial_domain TEXT,
    table_type TEXT, -- 'master', 'transactional', 'financial_statement', etc.
    row_count BIGINT DEFAULT 0,
    confidence_score NUMERIC(5,2) DEFAULT 1.0,
    last_profiled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(db_name, schema_name, table_name)
);

-- Column catalog to map specific details and semantic profiles
CREATE TABLE IF NOT EXISTS agent_column_catalog (
    id SERIAL PRIMARY KEY,
    db_name TEXT NOT NULL,
    schema_name TEXT NOT NULL,
    table_name TEXT NOT NULL,
    column_name TEXT NOT NULL,
    data_type TEXT NOT NULL,
    business_meaning TEXT,
    financial_concept TEXT,
    is_identifier BOOLEAN DEFAULT FALSE,
    is_date_column BOOLEAN DEFAULT FALSE,
    is_metric_column BOOLEAN DEFAULT FALSE,
    sample_values JSONB,
    null_percentage NUMERIC(5,2),
    distinct_count BIGINT,
    confidence_score NUMERIC(5,2) DEFAULT 1.0,
    embedding vector(1536), -- Vector representation of column metadata
    last_profiled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(db_name, schema_name, table_name, column_name)
);

-- Inferred relationships between tables (foreign keys or name matches)
CREATE TABLE IF NOT EXISTS agent_relationship_catalog (
    id SERIAL PRIMARY KEY,
    db_name TEXT NOT NULL,
    source_table TEXT NOT NULL,
    source_column TEXT NOT NULL,
    target_table TEXT NOT NULL,
    target_column TEXT NOT NULL,
    relationship_type TEXT, -- 'FK', 'inferred'
    confidence_score NUMERIC(5,2) NOT NULL,
    evidence TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(db_name, source_table, source_column, target_table, target_column)
);

-- Seedable dictionary mapping user terms to database columns/concepts
CREATE TABLE IF NOT EXISTS agent_financial_dictionary (
    id SERIAL PRIMARY KEY,
    term TEXT UNIQUE NOT NULL,
    aliases TEXT[] NOT NULL,
    meaning TEXT,
    formula TEXT,
    domain TEXT
);

-- Audit query memory and template feedback loops
CREATE TABLE IF NOT EXISTS agent_query_history (
    id SERIAL PRIMARY KEY,
    user_question TEXT NOT NULL,
    generated_sql TEXT,
    tables_used TEXT[],
    columns_used TEXT[],
    result_summary TEXT,
    execution_status TEXT, -- 'success', 'failed'
    error_message TEXT,
    execution_time_ms INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Seed initial financial dictionary
INSERT INTO agent_financial_dictionary (term, aliases, meaning, formula, domain) VALUES
('EPS', ARRAY['ttmeps', 'eps', 'earning_per_share', 'trailing_eps'], 'Earnings per share', 'PAT / Number of shares', 'valuation'),
('Market Cap', ARRAY['mcap', 'market_cap', 'market_capitalization', 'full_mcap'], 'Market Capitalization', 'Price * Shares Outstanding', 'valuation'),
('P/E', ARRAY['pe', 'p/e', 'pe_ratio', 'price_to_earnings'], 'Price to Earnings Ratio', 'Price / EPS', 'valuation'),
('P/B', ARRAY['pb', 'p/b', 'price_to_book'], 'Price to Book Ratio', 'Price / Book Value per Share', 'valuation'),
('ROE', ARRAY['roe', 'return_on_equity'], 'Return on Equity', 'PAT / Net Worth', 'profitability'),
('ROA', ARRAY['roa', 'return_on_assets'], 'Return on Assets', 'PAT / Total Assets', 'profitability')
ON CONFLICT (term) DO NOTHING;
