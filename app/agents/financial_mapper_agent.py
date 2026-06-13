import json
from loguru import logger
from app.schemas.agent_state import AgentState
from app.llm.client import get_llm
from app.config.config import settings
from app.utils.prompts import load_prompt
from app.core.database import get_memory_db_conn
from app.memory.schema_memory import get_schema_context

async def financial_mapper_node(state: AgentState) -> AgentState:
    """
    Financial Domain Mapper Agent.
    Maps business queries and concepts to target DB columns and table definitions.
    """
    logger.info("Financial Mapper Agent mapping query intent...")
    
    # 1. Fetch schema context from memory DB
    memory_pool = await get_memory_db_conn()
    if not memory_pool:
        logger.error("Memory DB pool not initialized for FinancialMapperAgent.")
        schema_context = "No schema memory catalog available"
    else:
        try:
            schema_context = await get_schema_context(memory_pool, limit=50)
        except Exception as e:
            logger.error(f"Error fetching schema context: {e}")
            schema_context = "Error retrieving schema catalog"

    # 2. LLM invocation
    llm = get_llm("small")
    prompt_template = load_prompt("financial_mapper.md")
    if not prompt_template:
        prompt_template = "Map this query to tables and columns. Query: {user_question}, Intent: {intent_json}, Schema: {schema_context}"

    prompt = prompt_template.format(
        user_question=state['user_question'],
        intent_json=json.dumps(state['intent']),
        schema_context=schema_context
    )
    
    custom_context = state.get("custom_context", "")
    if custom_context:
        prompt = f"{custom_context}\n\n{prompt}"
        
    try:
        response = await llm.ainvoke(prompt)
        content = response.content.strip().strip("`").replace("json\n", "").replace("\n", " ")
        recs = json.loads(content)
    except Exception as e:
        logger.error(f"Financial Domain Mapper failed: {e}")
        recs = {"tables": [], "columns": [], "joins": [], "confidence": 0.0}
        
    return {
        **state,
        "mapping_recommendations": recs,
        "required_tables": recs.get("tables", []),
        "required_columns": recs.get("columns", [])
    }
