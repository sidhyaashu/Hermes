from loguru import logger
from app.schemas.agent_state import AgentState
from app.llm.client import get_llm
from app.config.config import settings
from app.utils.prompts import load_prompt

async def query_repair_node(state: AgentState) -> AgentState:
    """
    Attempts to fix a failing SQL query using error logs and schema context.
    Increments retry count.
    """
    logger.info("Executing query repair...")
    if state['retry_count'] >= 2:
        logger.warning("Max retry limit reached. Skipping repair.")
        return state
        
    llm = get_llm("reasoning")
    prompt_template = load_prompt("query_repair.md")
    if not prompt_template:
        prompt_template = """
        The following SQL query failed during execution on the database:
        Query: {generated_sql}
        Error: {error_message}
        
        Database schema catalog:
        {schema_context}
        
        Identify the issue (e.g. wrong column name, missing join) and correct the query.
        Provide the raw corrected SQL ONLY. Do not enclose in markdown blocks.
        """
    prompt = prompt_template.format(
        generated_sql=state['generated_sql'],
        error_message=state['error_message'],
        schema_context=state['schema_context']
    )
    
    custom_context = state.get("custom_context", "")
    if custom_context:
        prompt = f"{custom_context}\n\n{prompt}"
        
    try:
        response = await llm.ainvoke(prompt)
        repaired_sql = response.content.strip().strip("`").replace("sql\n", "").replace("\n", " ")
    except Exception as e:
        logger.error(f"Query repair failed: {e}")
        repaired_sql = state['generated_sql']
        
    return {
        **state,
        "generated_sql": repaired_sql,
        "retry_count": state['retry_count'] + 1,
        "error_message": ""
    }
