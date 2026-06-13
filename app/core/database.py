import asyncpg
from app.config.config import settings
from loguru import logger

class DatabaseManager:
    def __init__(self):
        self.target_pool = None
        self.memory_pool = None

    async def init_pools(self):
        try:
            self.target_pool = await asyncpg.create_pool(
                host=settings.TARGET_DB_HOST,
                port=settings.TARGET_DB_PORT,
                database=settings.TARGET_DB_NAME,
                user=settings.TARGET_DB_USER,
                password=settings.TARGET_DB_PASSWORD,
                min_size=2,
                max_size=10
            )
            logger.info("Connected to Target Database successfully.")
        except Exception as e:
            logger.error(f"Failed to connect to Target DB: {e}")

        try:
            self.memory_pool = await asyncpg.create_pool(
                host=settings.MEMORY_DB_HOST,
                port=settings.MEMORY_DB_PORT,
                database=settings.MEMORY_DB_NAME,
                user=settings.MEMORY_DB_USER,
                password=settings.MEMORY_DB_PASSWORD,
                min_size=2,
                max_size=10
            )
            # Verify and update schema constraints/tables
            async with self.memory_pool.acquire() as conn:
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS agent_custom_context (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                    CREATE TABLE IF NOT EXISTS agent_chat_memory (
                        id SERIAL PRIMARY KEY,
                        session_id TEXT NOT NULL,
                        role TEXT NOT NULL,
                        content TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                    ALTER TABLE agent_column_catalog ADD COLUMN IF NOT EXISTS is_primary_key BOOLEAN DEFAULT FALSE;
                    ALTER TABLE agent_column_catalog ADD COLUMN IF NOT EXISTS is_foreign_key BOOLEAN DEFAULT FALSE;
                    ALTER TABLE agent_column_catalog ADD COLUMN IF NOT EXISTS is_indexed BOOLEAN DEFAULT FALSE;
                    ALTER TABLE agent_column_catalog ADD COLUMN IF NOT EXISTS index_name TEXT;
                """)
            logger.info("Connected to Memory Database successfully and updated schemas.")
        except Exception as e:
            logger.error(f"Failed to connect to Memory DB: {e}")

    async def close_pools(self):
        if self.target_pool:
            await self.target_pool.close()
        if self.memory_pool:
            await self.memory_pool.close()

db_manager = DatabaseManager()

async def init_db_pools():
    await db_manager.init_pools()

async def close_db_pools():
    await db_manager.close_pools()

async def get_target_db_conn():
    return db_manager.target_pool

async def get_memory_db_conn():
    return db_manager.memory_pool
