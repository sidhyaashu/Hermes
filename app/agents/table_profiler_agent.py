import json
from loguru import logger
from app.core.database import get_target_db_conn, get_memory_db_conn
from app.tools.profiling_tools import get_column_statistics
from app.llm.client import get_llm

async def run_table_profiler():
    """
    Finds columns in the agent_column_catalog that haven't been fully profiled (e.g. missing null_percentage).
    Computes distinct_count and null_percentage against the target DB.
    Uses LLM to classify the column and assign semantic meaning.
    Saves the enriched data back into the catalog.
    """
    target_pool = await get_target_db_conn()
    memory_pool = await get_memory_db_conn()
    
    if not target_pool or not memory_pool:
        logger.error("Database pools not initialized for TableProfilerAgent.")
        return
        
    logger.info("Starting deep column profiling...")
    
    # 1. Fetch unprofiled columns
    async with memory_pool.acquire() as conn:
        unprofiled = await conn.fetch("""
            SELECT c.db_name, c.schema_name, c.table_name, c.column_name, c.data_type, c.sample_values, t.row_count
            FROM agent_column_catalog c
            JOIN agent_table_catalog t 
              ON c.db_name = t.db_name AND c.schema_name = t.schema_name AND c.table_name = t.table_name
            WHERE c.null_percentage IS NULL OR c.business_meaning IS NULL
            LIMIT 50;
        """)
        
    if not unprofiled:
        logger.info("No unprofiled columns found.")
        return {"status": "success", "profiled_count": 0}
        
    llm = get_llm("small")
    profiled_count = 0
    
    for row in unprofiled:
        schema = row['schema_name']
        table = row['table_name']
        column = row['column_name']
        row_count = row['row_count'] or 0
        
        # 2. Extract Deep Stats from target database
        try:
            stats = await get_column_statistics(target_pool, schema, table, column, row_count)
        except Exception as e:
            logger.error(f"Failed to get stats for {schema}.{table}.{column}: {e}")
            continue
            
        # 3. LLM semantic inference
        prompt = f"""
        Analyze this database column from a financial database:
        Table Name: {table}
        Column Name: {column}
        Data Type: {row['data_type']}
        Sample Values: {row['sample_values']}
        Null Percentage: {stats['null_percentage']}%
        Distinct Count: {stats['distinct_count']} out of {row_count} total rows.
        
        Provide semantic profiling for this column. Return ONLY JSON in the following format, no markdown or explanations:
        {{
            "business_meaning": "Human readable description",
            "financial_concept": "Standard financial metric name or 'None'",
            "is_identifier": boolean,
            "is_date_column": boolean,
            "is_metric_column": boolean
        }}
        """
        
        try:
            response = await llm.ainvoke(prompt)
            content = response.content.strip().strip("`").replace("json\n", "").replace("\n", " ")
            semantics = json.loads(content)
        except Exception as e:
            logger.error(f"LLM profiling failed for {column}: {e}")
            semantics = {
                "business_meaning": "Unknown",
                "financial_concept": "None",
                "is_identifier": False,
                "is_date_column": False,
                "is_metric_column": False
            }
            
        # 4. Save enriched data
        async with memory_pool.acquire() as conn:
            await conn.execute("""
                UPDATE agent_column_catalog
                SET null_percentage = $1,
                    distinct_count = $2,
                    business_meaning = $3,
                    financial_concept = $4,
                    is_identifier = $5,
                    is_date_column = $6,
                    is_metric_column = $7,
                    last_profiled_at = CURRENT_TIMESTAMP
                WHERE db_name = $8 AND schema_name = $9 AND table_name = $10 AND column_name = $11
            """, 
            stats['null_percentage'], 
            stats['distinct_count'],
            semantics.get('business_meaning'),
            semantics.get('financial_concept'),
            bool(semantics.get('is_identifier')),
            bool(semantics.get('is_date_column')),
            bool(semantics.get('is_metric_column')),
            row['db_name'], schema, table, column)
            
        profiled_count += 1
        logger.info(f"Successfully profiled {schema}.{table}.{column}")
        
    return {"status": "success", "profiled_count": profiled_count}
