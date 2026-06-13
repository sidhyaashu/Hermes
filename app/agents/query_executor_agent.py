from loguru import logger
from app.schemas.agent_state import AgentState
from app.core.database import get_target_db_conn
from app.tools.safety_tools import check_query_safety
from app.tools.sql_tools import execute_target_query

async def sql_executor_node(state: AgentState) -> AgentState:
    """
    Validates SQL query safety (read-only, structural rules), then executes the query on target DB.
    """
    sql = state['generated_sql']
    logger.info(f"Executing SQL Query: {sql}")
    
    if not sql:
        return {**state, "validation_errors": ["No SQL Query generated"], "error_message": "No query generated"}
        
    # 1. Run safety checks (AST + blacklist keywords)
    is_safe, errors = check_query_safety(sql)
    if not is_safe:
        logger.warning(f"SQL Safety check failed: {errors}")
        return {**state, "validation_errors": errors, "error_message": "; ".join(errors)}
        
    # 2. Execute on target database
    target_pool = await get_target_db_conn()
    if not target_pool:
        return {**state, "error_message": "Target DB pool not initialized"}
        
    try:
        results = await execute_target_query(target_pool, sql)
        logger.info(f"SQL executed successfully. Returned {len(results)} rows.")
        return {**state, "query_result": results, "validation_errors": [], "error_message": ""}
    except Exception as e:
        logger.error(f"SQL execution error: {e}")
        return {**state, "error_message": str(e), "validation_errors": ["Execution Failed"]}
