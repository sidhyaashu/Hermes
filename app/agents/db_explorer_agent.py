from loguru import logger
from app.schemas.agent_state import AgentState
from app.core.database import get_target_db_conn, get_memory_db_conn
from app.memory.schema_memory import is_schema_catalog_empty, populate_schema_catalog, get_schema_context

async def schema_memory_node(state: AgentState) -> AgentState:
    """
    Checks the schema catalog in memory.
    If empty, triggers db exploration to populate schema catalog.
    Populates schema_context in the state with table schema details.
    """
    logger.info("Checking schema memory and exploring databases...")
    memory_pool = await get_memory_db_conn()
    target_pool = await get_target_db_conn()
    
    if not memory_pool or not target_pool:
        logger.error("DB connection pools are not initialized. Cannot check schema memory.")
        return {**state, "schema_context": "No DB connection pool"}
        
    try:
        # Check if catalog is empty and explore target DB if needed
        is_empty = await is_schema_catalog_empty(memory_pool)
        if is_empty:
            await populate_schema_catalog(target_pool, memory_pool)
            
        # Retrieve context from schema memory
        schema_context = await get_schema_context(memory_pool, limit=50)
    except Exception as e:
        logger.error(f"Error during schema discovery or catalog retrieval: {e}")
        schema_context = f"Error retrieving schema: {str(e)}"
        
    return {**state, "schema_context": schema_context}
