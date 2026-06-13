-- Create sample target financial tables for testing
CREATE TABLE IF NOT EXISTS industry_master (
    ind_code INT PRIMARY KEY,
    ind_name VARCHAR(100),
    sector VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS company_master (
    fincode INT PRIMARY KEY,
    scripcode VARCHAR(10) UNIQUE,
    symbol VARCHAR(20) UNIQUE,
    compname VARCHAR(150),
    s_name VARCHAR(50),
    isin VARCHAR(12) UNIQUE,
    ind_code INT REFERENCES industry_master(ind_code),
    industry_name VARCHAR(100),
    sector VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS company_equity_cons (
    id SERIAL PRIMARY KEY,
    fincode INT REFERENCES company_master(fincode),
    date DATE NOT NULL,
    mcap NUMERIC(15,2),
    mcap_ff NUMERIC(15,2),
    close_price NUMERIC(10,2),
    ttmeps NUMERIC(10,2),
    pe NUMERIC(10,2),
    pb NUMERIC(10,2),
    roe NUMERIC(5,2),
    roa NUMERIC(5,2),
    div_yield NUMERIC(5,2)
);

CREATE TABLE IF NOT EXISTS finance_pl (
    id SERIAL PRIMARY KEY,
    fincode INT REFERENCES company_master(fincode),
    year_end DATE NOT NULL,
    period_months INT,
    standalone_or_consolidated VARCHAR(3), -- 'STD' or 'CON'
    sales NUMERIC(15,2),
    other_income NUMERIC(15,2),
    total_income NUMERIC(15,2),
    ebitda NUMERIC(15,2),
    depreciation NUMERIC(15,2),
    interest NUMERIC(15,2),
    tax NUMERIC(15,2),
    pat NUMERIC(15,2)
);

-- Seed sample data
INSERT INTO industry_master (ind_code, ind_name, sector) VALUES
(10, 'Private Banks', 'Financial Services'),
(20, 'Information Technology', 'Technology'),
(30, 'Automobile', 'Consumer Discretionary')
ON CONFLICT (ind_code) DO NOTHING;

INSERT INTO company_master (fincode, scripcode, symbol, compname, s_name, isin, ind_code, industry_name, sector) VALUES
(1001, '500180', 'HDFCBANK', 'HDFC Bank Limited', 'HDFC Bank', 'INE040A01034', 10, 'Private Banks', 'Financial Services'),
(1002, '532174', 'ICICIBANK', 'ICICI Bank Limited', 'ICICI Bank', 'INE090A01021', 10, 'Private Banks', 'Financial Services'),
(1003, '500325', 'RELIANCE', 'Reliance Industries Limited', 'Reliance', 'INE002A01018', 30, 'Automobile', 'Energy')
ON CONFLICT (fincode) DO NOTHING;

INSERT INTO company_equity_cons (fincode, date, mcap, mcap_ff, close_price, ttmeps, pe, pb, roe, roa, div_yield) VALUES
(1001, '2026-06-02', 1200000.00, 950000.00, 1600.00, 85.50, 18.71, 2.50, 16.50, 1.95, 1.20),
(1002, '2026-06-02', 850000.00, 680000.00, 1150.00, 68.20, 16.86, 2.80, 17.20, 2.10, 0.90),
(1003, '2026-06-02', 1750000.00, 1100000.00, 2450.00, 112.40, 21.79, 1.90, 11.20, 1.30, 0.80)
ON CONFLICT DO NOTHING;

INSERT INTO finance_pl (fincode, year_end, period_months, standalone_or_consolidated, sales, pat) VALUES
(1001, '2025-03-31', 12, 'CON', 150000.00, 60000.00),
(1001, '2025-03-31', 12, 'STD', 140000.00, 55000.00),
(1002, '2025-03-31', 12, 'CON', 120000.00, 40000.00),
(1003, '2025-03-31', 12, 'CON', 800000.00, 750000.00)
ON CONFLICT DO NOTHING;
