import itertools
from loguru import logger
from app.core.database import get_memory_db_conn

async def run_relationship_discovery():
    """
    Identifies relationships between tables by finding matching identifier columns.
    If two tables share an identifier column (based on name or semantic meaning),
    it records an inferred relationship edge in the relationship catalog.
    """
    memory_pool = await get_memory_db_conn()
    
    if not memory_pool:
        logger.error("Memory database pool not initialized for RelationshipAgent.")
        return
        
    logger.info("Starting relationship discovery...")
    
    # 1. Fetch all identifier columns
    async with memory_pool.acquire() as conn:
        identifiers = await conn.fetch("""
            SELECT db_name, schema_name, table_name, column_name, distinct_count, financial_concept
            FROM agent_column_catalog
            WHERE is_identifier = TRUE
            ORDER BY table_name, column_name;
        """)
        
    if not identifiers:
        logger.info("No identifier columns found to discover relationships.")
        return {"status": "success", "relationships_discovered": 0}
        
    edges_found = 0
    
    async with memory_pool.acquire() as conn:
        # Compare all pairs
        for a, b in itertools.combinations(identifiers, 2):
            if a['table_name'] == b['table_name']:
                continue
                
            if a['column_name'].lower() == b['column_name'].lower() or \
               (a['financial_concept'] and b['financial_concept'] and a['financial_concept'] == b['financial_concept'] and a['financial_concept'] != "None"):
               
                confidence = 0.8
                evidence = f"Matching identifier names: {a['column_name']} and {b['column_name']}."
                if a['financial_concept'] == b['financial_concept'] and a['financial_concept'] != "None":
                    evidence = f"Matching financial concept: {a['financial_concept']}."
                    confidence = 0.9

                await conn.execute("""
                    INSERT INTO agent_relationship_catalog 
                    (db_name, source_table, source_column, target_table, target_column, relationship_type, confidence_score, evidence)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                    ON CONFLICT (db_name, source_table, source_column, target_table, target_column)
                    DO UPDATE SET confidence_score = EXCLUDED.confidence_score, evidence = EXCLUDED.evidence
                """, a['db_name'], a['table_name'], a['column_name'], b['table_name'], b['column_name'], "inferred", confidence, evidence)
                
                edges_found += 1
                logger.info(f"Discovered relationship: {a['table_name']}.{a['column_name']} -> {b['table_name']}.{b['column_name']}")

    return {"status": "success", "relationships_discovered": edges_found}
