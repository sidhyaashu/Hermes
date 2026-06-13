import json
from loguru import logger
from app.schemas.agent_state import AgentState
from app.llm.client import get_llm
from app.config.config import settings
from app.utils.prompts import load_prompt
from app.tools.safety_tools import check_query_safety

async def sql_validator_node(state: AgentState) -> AgentState:
    """
    SQL Validator Agent.
    Performs safety, parsing, and logical validation on generated queries.
    """
    logger.info("SQL Validator Agent validating generated query...")
    sql = state.get("generated_sql", "")
    
    if not sql:
        return {**state, "validation_errors": ["No SQL query generated."]}
        
    # 1. Run local AST safety checks (read-only, whitelist)
    is_safe, ast_errors = check_query_safety(sql)
    if not is_safe:
        logger.warning(f"AST Safety checks failed: {ast_errors}")
        return {**state, "validation_errors": ast_errors}
        
    # 2. Perform LLM logical validation
    llm = get_llm("small")
    prompt_template = load_prompt("sql_validator.md")
    if not prompt_template:
        prompt_template = """
        Validate this query against the planned structure.
        Query: {generated_sql}
        Plan: {sql_plan}
        If invalid, output INVALID: reason. Otherwise output VALID.
        """
    prompt = prompt_template.format(
        user_question=state['user_question'],
        sql_plan=json.dumps(state.get('sql_plan', {})),
        generated_sql=sql,
        schema_context=state.get('schema_context', '')
    )
    
    custom_context = state.get("custom_context", "")
    if custom_context:
        prompt = f"{custom_context}\n\n{prompt}"
        
    errors = []
    try:
        response = await llm.ainvoke(prompt)
        decision = response.content.strip()
        if decision.startswith("INVALID"):
            reason = decision.split("INVALID:", 1)[1].strip()
            logger.warning(f"LLM SQL Validation failed: {reason}")
            errors.append(f"Logical validation error: {reason}")
    except Exception as e:
        logger.error(f"SQL Validator LLM invocation failed: {e}")
        
    return {**state, "validation_errors": errors}
