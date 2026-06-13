import asyncpg
from typing import Optional, Dict, Any

async def lookup_financial_term(pool: asyncpg.Pool, term: str) -> Optional[Dict[str, Any]]:
    """
    Searches the agent_financial_dictionary for a term mapping.
    """
    if not term:
        return None
        
    query = """
        SELECT term, aliases, meaning, formula, domain
        FROM agent_financial_dictionary
        WHERE term ILIKE $1 OR $1 = ANY(aliases)
        LIMIT 1;
    """
    async with pool.acquire() as conn:
        record = await conn.fetchrow(query, term)
        if record:
            return dict(record)
    return None
