from app.schemas.agent_state import AgentState
from loguru import logger

async def result_validator_node(state: AgentState) -> AgentState:
    """
    Examines the output of the SQL Executor.
    Checks for empty result sets, exceptionally large results, or null-heavy results.
    If anomalies are found, it can trigger a query repair or flag the output for the answer formatter.
    """
    result = state.get("query_result", [])
    error_message = state.get("error_message", "")
    
    # If there's already an execution error, let the repair node handle it.
    if error_message:
        return state
        
    if not result:
        msg = "The query executed successfully but returned zero rows."
        logger.warning(msg)
        # We don't necessarily treat empty results as hard failures, 
        # but we note it in the final answer context.
        return {**state, "error_message": msg}
        
    if len(result) > 500:
        msg = f"The query returned a very large result set ({len(result)} rows). Consider adding LIMIT."
        logger.warning(msg)
        # We could flag this as an error to force repair, but for now we just log it.
        
    # Basic check for nulls in the first row
    first_row = result[0]
    null_count = sum(1 for v in first_row.values() if v is None)
    if null_count == len(first_row):
        msg = "The query returned rows with all NULL values."
        logger.warning(msg)
        
    return state
