import asyncpg
import json
from typing import Dict, Any

async def get_row_count(pool: asyncpg.Pool, schema: str, table: str) -> int:
    query = f'SELECT COUNT(*) FROM "{schema}"."{table}"'
    async with pool.acquire() as conn:
        return await conn.fetchval(query)

async def sample_rows(pool: asyncpg.Pool, schema: str, table: str, limit: int = 2) -> str:
    query = f'SELECT * FROM "{schema}"."{table}" LIMIT {limit}'
    async with pool.acquire() as conn:
        records = await conn.fetch(query)
        # Convert record structures to serialized json dump format
        return json.dumps([dict(r) for r in records], default=str)

async def get_column_statistics(pool: asyncpg.Pool, schema: str, table: str, column: str, total_rows: int) -> Dict[str, Any]:
    if total_rows == 0:
        return {"null_percentage": 0.0, "distinct_count": 0}
        
    query = f'''
        SELECT 
            COUNT(DISTINCT "{column}") as distinct_count,
            SUM(CASE WHEN "{column}" IS NULL THEN 1 ELSE 0 END) as null_count
        FROM "{schema}"."{table}"
    '''
    async with pool.acquire() as conn:
        result = await conn.fetchrow(query)
        null_count = result['null_count'] or 0
        distinct_count = result['distinct_count'] or 0
        null_percentage = round((null_count / total_rows) * 100, 2)
        
        return {
            "null_percentage": float(null_percentage),
            "distinct_count": int(distinct_count)
        }
