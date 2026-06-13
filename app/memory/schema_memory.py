import json
import asyncpg
from loguru import logger
from app.tools.schema_tools import (
    list_target_tables, 
    get_table_schema_details,
    get_primary_keys,
    get_foreign_keys,
    get_indexed_columns
)
from app.tools.profiling_tools import get_row_count, sample_rows

async def is_schema_catalog_empty(memory_pool: asyncpg.Pool) -> bool:
    """Checks if the agent table catalog has cached metadata."""
    async with memory_pool.acquire() as conn:
        count = await conn.fetchval("SELECT COUNT(*) FROM agent_table_catalog")
    return count == 0

async def populate_schema_catalog(target_pool: asyncpg.Pool, memory_pool: asyncpg.Pool):
    """Explores the target database and writes table and column metadata to the memory catalog."""
    logger.info("Empty schema catalog. Performing database exploration...")
    try:
        tables = await list_target_tables(target_pool)
        
        # Fetch metadata constraints
        pks = await get_primary_keys(target_pool)
        fks = await get_foreign_keys(target_pool)
        indexes = await get_indexed_columns(target_pool)
        
        async with memory_pool.acquire() as conn:
            # 1. Populate basic tables and columns
            for t in tables:
                schema_name = t['table_schema']
                table_name = t['table_name']
                row_cnt = await get_row_count(target_pool, schema_name, table_name)
                
                # Write to table catalog
                await conn.execute("""
                    INSERT INTO agent_table_catalog (db_name, schema_name, table_name, row_count, table_type)
                    VALUES ($1, $2, $3, $4, $5)
                    ON CONFLICT (db_name, schema_name, table_name) DO NOTHING
                """, "financial_db", schema_name, table_name, row_cnt, "inferred")
                
                # Retrieve column specs
                cols = await get_table_schema_details(target_pool, schema_name, table_name)
                samples = await sample_rows(target_pool, schema_name, table_name, limit=2)
                for c in cols:
                    await conn.execute("""
                        INSERT INTO agent_column_catalog (db_name, schema_name, table_name, column_name, data_type, sample_values)
                        VALUES ($1, $2, $3, $4, $5, $6)
                        ON CONFLICT (db_name, schema_name, table_name, column_name) DO NOTHING
                    """, "financial_db", schema_name, table_name, c['column_name'], c['data_type'], samples)
            
            # 2. Enrich primary keys
            for pk in pks:
                await conn.execute("""
                    UPDATE agent_column_catalog
                    SET is_primary_key = TRUE, is_identifier = TRUE
                    WHERE schema_name = $1 AND table_name = $2 AND column_name = $3
                """, pk['table_schema'], pk['table_name'], pk['column_name'])
                
            # 3. Enrich indexed columns
            for idx in indexes:
                await conn.execute("""
                    UPDATE agent_column_catalog
                    SET is_indexed = TRUE, index_name = $1
                    WHERE table_name = $2 AND column_name = $3
                """, idx['index_name'], idx['table_name'], idx['column_name'])
                
            # 4. Enrich foreign keys and catalog relationships
            for fk in fks:
                # Update catalog flag
                await conn.execute("""
                    UPDATE agent_column_catalog
                    SET is_foreign_key = TRUE
                    WHERE schema_name = $1 AND table_name = $2 AND column_name = $3
                """, fk['source_schema'], fk['source_table'], fk['source_column'])
                
                # Save constraint relationship
                await conn.execute("""
                    INSERT INTO agent_relationship_catalog 
                    (db_name, source_table, source_column, target_table, target_column, relationship_type, confidence_score, evidence)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                    ON CONFLICT (db_name, source_table, source_column, target_table, target_column) DO NOTHING
                """, "financial_db", fk['source_table'], fk['source_column'], fk['target_table'], fk['target_column'], "FK", 1.0, "Database Foreign Key Constraint")
                
        logger.info("Database exploration completed and catalog cached.")
    except Exception as e:
        logger.error(f"Error during schema discovery in memory: {e}")
        raise e

async def get_schema_context(memory_pool: asyncpg.Pool, limit: int = 100) -> str:
    """Retrieves schema definitions, constraints, indexes, and relationships to format LLM schema context."""
    async with memory_pool.acquire() as conn:
        # Get column details including primary key, foreign key, indexes
        columns = await conn.fetch("""
            SELECT schema_name, table_name, column_name, data_type, sample_values, 
                   is_primary_key, is_foreign_key, is_indexed, index_name
            FROM agent_column_catalog
            ORDER BY table_name, column_name
            LIMIT $1;
        """, limit)
        
        # Get known relationships
        relationships = await conn.fetch("""
            SELECT source_table, source_column, target_table, target_column, relationship_type, confidence_score, evidence
            FROM agent_relationship_catalog
        """)
        
    schema_parts = ["## TARGET DATABASE SCHEMA DETAILS"]
    for r in columns:
        attrs = []
        if r['is_primary_key']:
            attrs.append("PRIMARY KEY")
        if r['is_foreign_key']:
            attrs.append("FOREIGN KEY")
        if r['is_indexed']:
            attrs.append(f"INDEXED (Index: {r['index_name']})")
        
        attr_str = f" [{', '.join(attrs)}]" if attrs else ""
        schema_parts.append(
            f"Table: {r['schema_name']}.{r['table_name']}, Column: {r['column_name']}, Type: {r['data_type']}{attr_str}, Samples: {r['sample_values']}"
        )
        
    if relationships:
        schema_parts.append("\n## KNOWN TABLE RELATIONSHIPS (FOREIGN KEYS)")
        for rel in relationships:
            schema_parts.append(
                f"- {rel['source_table']}.{rel['source_column']} references {rel['target_table']}.{rel['target_column']} (Type: {rel['relationship_type']}, Confidence: {rel['confidence_score']})"
            )
            
    return "\n".join(schema_parts)

