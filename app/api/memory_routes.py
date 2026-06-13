from fastapi import APIRouter, HTTPException
from app.core.database import get_memory_db_conn

router = APIRouter()

@router.get("/memory/tables")
async def get_cached_tables():
    pool = await get_memory_db_conn()
    if not pool:
        raise HTTPException(status_code=500, detail="Memory database pool not initialized.")
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT schema_name, table_name, row_count, table_type, last_profiled_at FROM agent_table_catalog")
        return [dict(r) for r in rows]

@router.get("/memory/columns/{table_name}")
async def get_cached_columns(table_name: str):
    pool = await get_memory_db_conn()
    if not pool:
        raise HTTPException(status_code=500, detail="Memory database pool not initialized.")
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT column_name, data_type, sample_values, is_identifier, is_date_column, is_metric_column 
            FROM agent_column_catalog 
            WHERE table_name = $1
        """, table_name)
        return [dict(r) for r in rows]

@router.get("/memory/history")
async def get_query_history():
    pool = await get_memory_db_conn()
    if not pool:
        raise HTTPException(status_code=500, detail="Memory database pool not initialized.")
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT user_question, generated_sql, execution_status, error_message, created_at FROM agent_query_history ORDER BY created_at DESC LIMIT 100")
        return [dict(r) for r in rows]
