import asyncpg
from typing import Optional, Dict, Any, List

from loguru import logger

async def resolve_metric_name(pool: asyncpg.Pool, metric_query: str) -> Optional[Dict[str, Any]]:
    """
    Searches the agent_financial_dictionary for a metric mapping.
    """
    if not metric_query:
        return None
        
    query = """
        SELECT term, aliases, meaning, formula, domain
        FROM agent_financial_dictionary
        WHERE term ILIKE $1 OR $1 = ANY(aliases)
        LIMIT 1;
    """
    async with pool.acquire() as conn:
        record = await conn.fetchrow(query, metric_query)
        if record:
            return dict(record)
    return None

