import asyncpg
from typing import List, Dict, Any
from app.config.config import settings

async def execute_target_query(pool: asyncpg.Pool, sql: str) -> List[Dict[str, Any]]:
    """Executes a SELECT query on the target database with a statement timeout."""
    async with pool.acquire() as conn:
        await conn.execute(f"SET statement_timeout = {settings.SQL_STATEMENT_TIMEOUT_MS};")
        records = await conn.fetch(sql)
        return [dict(r) for r in records]
