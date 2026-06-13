import asyncpg
from typing import List, Dict

async def list_target_tables(pool: asyncpg.Pool) -> List[Dict]:
    query = """
        SELECT table_schema, table_name
        FROM information_schema.tables
        WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
          AND table_type = 'BASE TABLE'
        ORDER BY table_schema, table_name;
    """
    async with pool.acquire() as conn:
        return [dict(r) for r in await conn.fetch(query)]

async def get_table_schema_details(pool: asyncpg.Pool, schema: str, table: str) -> List[Dict]:
    query = """
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns
        WHERE table_schema = $1 AND table_name = $2
        ORDER BY ordinal_position;
    """
    async with pool.acquire() as conn:
        return [dict(r) for r in await conn.fetch(query, schema, table)]

async def get_primary_keys(pool: asyncpg.Pool) -> List[Dict]:
    query = """
        SELECT
            kcu.table_schema,
            kcu.table_name,
            kcu.column_name
        FROM
            information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
              AND tc.table_schema = kcu.table_schema
        WHERE tc.constraint_type = 'PRIMARY KEY';
    """
    async with pool.acquire() as conn:
        return [dict(r) for r in await conn.fetch(query)]

async def get_foreign_keys(pool: asyncpg.Pool) -> List[Dict]:
    query = """
        SELECT
            tc.table_schema AS source_schema,
            tc.table_name AS source_table,
            kcu.column_name AS source_column,
            ccu.table_schema AS target_schema,
            ccu.table_name AS target_table,
            ccu.column_name AS target_column
        FROM
            information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
              AND tc.table_schema = kcu.table_schema
            JOIN information_schema.constraint_column_usage ccu
              ON ccu.constraint_name = tc.constraint_name
              AND ccu.table_schema = tc.table_schema
        WHERE tc.constraint_type = 'FOREIGN KEY';
    """
    async with pool.acquire() as conn:
        return [dict(r) for r in await conn.fetch(query)]

async def get_indexed_columns(pool: asyncpg.Pool) -> List[Dict]:
    query = """
        SELECT
            t.relname AS table_name,
            a.attname AS column_name,
            i.relname AS index_name
        FROM
            pg_class t,
            pg_class i,
            pg_index ix,
            pg_attribute a
        WHERE
            t.oid = ix.indrelid
            AND i.oid = ix.indexrelid
            AND a.attrelid = t.oid
            AND a.attnum = ANY(ix.indkey)
            AND t.relkind = 'r'
            AND t.relname NOT LIKE 'pg_%'
            AND t.relname NOT LIKE 'sql_%';
    """
    async with pool.acquire() as conn:
        return [dict(r) for r in await conn.fetch(query)]

