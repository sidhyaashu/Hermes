import asyncpg
from loguru import logger

async def save_query_history(
    memory_pool: asyncpg.Pool,
    user_question: str,
    generated_sql: str,
    status: str,
    error_message: str = ""
):
    """Saves a query execution event into the agent query history table in the memory DB."""
    try:
        async with memory_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO agent_query_history (user_question, generated_sql, execution_status, error_message)
                VALUES ($1, $2, $3, $4)
            """, user_question, generated_sql, status, error_message)
    except Exception as e:
        logger.error(f"Failed to save history in query_memory: {e}")
