Given the SQL execution plan and database schema below, write a safe, read-only PostgreSQL SELECT statement.

SQL Query Plan:
{sql_plan}

Schema context:
{schema_context}

User question:
"{user_question}"

Intent breakdown:
{intent}

IMPORTANT RULES:
1. Generate a valid PostgreSQL SELECT query following the plan joins, filters, and limit.
2. Enforce case-insensitive matching where appropriate (e.g. using ILIKE or LOWER for company name/symbols).
3. Do not include any DDL, write statements, or metadata modifications.
4. Output the RAW SQL query ONLY. Do not wrap it in markdown block quotes (e.g. do NOT include ```sql). No explanations, no introduction.
