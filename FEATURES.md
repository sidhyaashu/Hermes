# Features List - Advanced DB Query Multi-Agent

This document tracks the advanced architectural features implemented inside the `db_query_agent` service.

---

## 1. Modular Architecture & Directory Layout
* Organized codebase into specialized directories (`core`, `config`, `llm`, `utils`, `api`, `agents`, `schemas`, `tools`, `graph`) implementing separation of concerns.
* Centralized LLM client initialization and database pooling.

---

## 2. Dynamic Schema Discovery (Constraint & Index Aware)
* **Metadata Queries**: Discovers table catalog schema dynamically by querying database system tables (`information_schema.tables`, `information_schema.columns`).
* **Deep DDL Analysis**: Automatically extracts **Primary Keys (PK)**, **Foreign Keys (FK)**, and **Index Definitions** (via `pg_indexes` and `pg_constraint`).
* **Metadata Caching**: Caches discovered keys, index definitions, and column metadata flags (`is_primary_key`, `is_foreign_key`, `is_indexed`) in the PostgreSQL-backed memory catalog.
* **Smart Schema Context**: Formats dynamic catalogs into rich LLM prompts that list indexes and database relationships explicitly, optimizing join performance.

---

## 3. Persistent Guidelines & PDF Context Ingestion APIs
* **Text instructions API (`POST /api/v1/instructions`)**: Persists custom instruction prompt rules in the database.
* **PDF Upload API (`POST /api/v1/upload-pdf`)**: Extracts plain text from database layout documentation PDFs using `pypdf` and registers it.
* **Guideline Injection**: Automatically prepends custom system instructions and PDF reference structures to all agent prompt templates.

---

## 4. Sliding-Window Dialog Compaction Chat Memory
* **Persistent Sessions (`agent_chat_memory`)**: Stores user-assistant dialogue loops session-by-session verbatim in the memory database.
* **Dialogue Compaction**: Compiles the recent sliding window turns (last 6 messages) as text chat context for intent parsing.
* **Conversational References**: Allows the parser to understand pronouns and context references (e.g. User: *"HDFC Bank"* -> User: *"What is its P/E ratio?"* -> Parser correctly resolves *"its"* to *"HDFC Bank"*).

---

## 5. Chain-of-Thought (CoT) Intent Parsing
* **Step-by-step Reasoning**: Intent parser generates a detailed `reasoning_thought` explanation step detailing how it maps metric strings and resolves relative pronouns before outputting target parameters.

---

## 6. Human-in-the-Loop (HITL) Disambiguation & Database-Agnostic Resolution
* **Ambiguity Detection**: Fuzzy entity searches dynamically map search queries to the relevant table based on the schema catalog. If multiple rows are found, it flags them as ambiguous.
* **Options Payload**: Bypasses compilation pipeline to immediately format selection prompts and return option JSON structures back to the client REST payload.
* **Database-Agnostic Option Formatting**: Dynamically detects key fields (e.g., matching name/title/id/code) in the database records to format markdown options without hardcoding specific columns.
* **Dynamic Lookup Overrides**: Supports `resolved_entity_id` overrides on query payloads to dynamically select and query the user-selected option in subsequent turns.

---

## 7. Safety Sandbox AST Verification
* **AST Validation**: Blocks DDL/DML write actions (INSERT, UPDATE, DELETE, CREATE, DROP, ALTER) and dangerous keywords using `sqlglot` AST parsing.
* **System Call Prevention**: Prohibits postgres configuration calls (e.g. `pg_sleep`, `pg_read_file`, `set_config`).

---

## 8. Reflection & Query Repair Loop
* **Self-Correction Node**: Catches database execution failures and invokes a query repair agent node that evaluates error trace logs to fix joints, tables, or column references.

---

## 9. Few-Shot Query Templates & Dynamic Semantic Learning
* **Sequence-Based Matching**: Computes textual similarities between active queries and successful execution history in `agent_query_history` using `difflib.SequenceMatcher` to fetch the top-3 best matches.
* **Few-Shot Planner & Generator**: Automatically injects matched query examples into prompt contexts to boost Text-to-SQL logic accuracy.
* **Dynamic Guideline Extraction**: Ingestion routes parse custom text instructions and documentation PDFs dynamically via LLM-small to extract glossary terms and database column aliases.
* **Continuous Auto-Learning**: Automatically maps terms from successfully executed query projections back to the semantic dictionary (`agent_financial_dictionary`) on-the-fly.

---

## 10. Complex Mathematical Execution Engine
* **Math Agent Node**: Generates Python calculation scripts dynamically based on user requests for calculus, algebra, statistics, integrals, and equations.
* **Math Execution Tool (`math_tool.py`)**: Executes generated Python scripts inside a safe memory-bound context preloaded with SymPy, NumPy, and SciPy math engines.
* **Supervisor Routing**: Recognizes purely mathematical queries at the graph entry point and routes them directly to the math execution pipeline, bypassing DB routing rules.

---

## 11. Autonomous Data Science & Visualization Agent
* **Data Science Agent Node**: Analyzes raw SQL results and generates custom Python scripts utilizing Pandas, NumPy, Scikit-learn, and Statsmodels for analytical post-processing (forecasting, regressions, correlations, clustering).
* **Plot Generation & Rendering**: Dynamically creates charts and trend lines (via Matplotlib & Seaborn), saves them to the `outputs/` folder, and mounts them to the FastAPI static router for inline client rendering.
* **Auto-Routing Trigger**: Execution checks detect plotting or analysis keywords (e.g. *plot*, *forecast*, *regression*) and dynamically route the query results to the Data Science pipeline.

---

## 12. Future Enhancements & Improvements
* **Dialect-Agnostic SQL Generation**: Planned abstract connection interfaces and dynamic AST parsing using `sqlglot` to support multiple backends (PostgreSQL, MySQL, SQLite, Snowflake, BigQuery) zero-shot.
* **Vector-based Schema Catalog Retrieval**: Scaling the metadata prompt injection to 1000+ columns using cosine similarity column search in memory.

