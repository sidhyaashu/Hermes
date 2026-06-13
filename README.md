# Advanced Multi-Agent Database-Agnostic (or Zero-Shot Database) Agents

An intelligent query and db discovery agent constructed using **FastAPI**, **LangGraph**, and **OpenRouter (LLMs)**. The system dynamically catalogs the database tables, schemas, and values into a local metadata memory catalog database (utilizing `pgvector` for column embedding mapping) and answers questions by generating and executing validated PostgreSQL read-only queries.

## Tech Stack
- **FastAPI** for API router paths
- **LangGraph** for multi-agent workflow
- **OpenRouter** for model orchestration (Claude 3.5 Sonnet / Gemini 2.5 Pro)
- **PostgreSQL + pgvector** for target database and agent catalog memory
- **Redis** for runtime cache
- **Sqlglot** for AST query safety verification

---

## Getting Started

### 1. Environment Configuration
Create a `.env` file in the root directory (based on `.env.example`):
```env
OPENROUTER_API_KEY="your_openrouter_api_key"
```

### 2. Startup with Docker Compose
Spin up the backend application along with the PostgreSQL containers (memory DB and target DB initialized and seeded automatically):
```bash
docker-compose up --build -d
```

---

## API Endpoints

### 1. Health Status Check
- **GET** `http://localhost:8000/health`
- Returns system state.

### 2. Manual Database Exploration & Seed mapping
- **POST** `http://localhost:8000/api/v1/explore-db`
- Scans `financial_db` schemas and writes tables, datatypes, row count estimates, and sample rows to `agent_memory_db`.

### 3. Financial Query Agent
- **POST** `http://localhost:8000/api/v1/query`
- **Request Body:**
  ```json
  {
    "question": "What is the EPS and Market Cap of HDFC Bank on 2026-06-02?"
  }
  ```
- **Response:**
  ```json
  {
    "question": "What is the EPS and Market Cap of HDFC Bank on 2026-06-02?",
    "sql": "SELECT cm.compname, ce.date, ce.ttmeps, ce.mcap FROM company_master cm JOIN company_equity_cons ce ON cm.fincode = ce.fincode WHERE cm.symbol = 'HDFCBANK';",
    "result": [{"compname": "HDFC Bank Limited", "date": "2026-06-02", "ttmeps": 85.50, "mcap": 1200000.00}],
    "answer": "...Markdown Output..."
  }
  ```

### 4. Memory Tables Catalog
- **GET** `http://localhost:8000/api/v1/memory/tables`
- Returns cached metadata about tables, purposes, domains, and last profiled dates.
