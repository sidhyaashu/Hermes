from fastapi import APIRouter, HTTPException
from app.core.database import get_target_db_conn, get_memory_db_conn
from app.tools.schema_tools import list_target_tables, get_table_schema_details
from app.tools.profiling_tools import get_row_count, sample_rows
import json
from loguru import logger

router = APIRouter()

@router.post("/explore-db")
async def explore_database():
    target_pool = await get_target_db_conn()
    memory_pool = await get_memory_db_conn()
    
    if not target_pool or not memory_pool:
        raise HTTPException(status_code=500, detail="Database pools not initialized.")
        
    try:
        tables = await list_target_tables(target_pool)
        profiled_tables = []
        
        async with memory_pool.acquire() as conn:
            for t in tables:
                schema_name = t['table_schema']
                table_name = t['table_name']
                row_cnt = await get_row_count(target_pool, schema_name, table_name)
                
                # Insert or update table catalog
                await conn.execute("""
                    INSERT INTO agent_table_catalog (db_name, schema_name, table_name, row_count, table_type)
                    VALUES ($1, $2, $3, $4, $5)
                    ON CONFLICT (db_name, schema_name, table_name)
                    DO UPDATE SET row_count = EXCLUDED.row_count, last_profiled_at = CURRENT_TIMESTAMP
                """, "financial_db", schema_name, table_name, row_cnt, "master")
                
                # Fetch and catalog columns
                cols = await get_table_schema_details(target_pool, schema_name, table_name)
                samples = await sample_rows(target_pool, schema_name, table_name, limit=2)
                for c in cols:
                    await conn.execute("""
                        INSERT INTO agent_column_catalog (db_name, schema_name, table_name, column_name, data_type, sample_values)
                        VALUES ($1, $2, $3, $4, $5, $6)
                        ON CONFLICT (db_name, schema_name, table_name, column_name)
                        DO UPDATE SET data_type = EXCLUDED.data_type, sample_values = EXCLUDED.sample_values, last_profiled_at = CURRENT_TIMESTAMP
                    """, "financial_db", schema_name, table_name, c['column_name'], c['data_type'], json.dumps(samples))
                    
                profiled_tables.append(f"{schema_name}.{table_name} ({row_cnt} rows)")
                
        return {"status": "success", "message": "Exploration finished successfully", "profiled_tables": profiled_tables}
    except Exception as e:
        logger.exception("Manual database exploration failed")
        raise HTTPException(status_code=500, detail=str(e))
