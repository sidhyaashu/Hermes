from loguru import logger
from app.schemas.agent_state import AgentState
from app.llm.client import get_llm
from app.config.config import settings
from app.utils.prompts import load_prompt, get_custom_context
from app.core.database import get_memory_db_conn

async def supervisor_node(state: AgentState) -> AgentState:
    """
    Supervisor Agent coordinates routing.
    Determines if the question is "explain_schema" or "generate_sql".
    Enforces API key presence and loads custom guidelines/context.
    """
    logger.info("Supervisor Agent classifying question...")
    user_question = state.get("user_question", "")
    
    # Enforce API key configuration
    if not settings.OPENROUTER_API_KEY or "your_openrouter" in settings.OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY is not configured. An active LLM key is required to query dynamic database schemas.")
        
    # Load user instructions and PDF context dynamically
    memory_pool = await get_memory_db_conn()
    custom_context = ""
    if memory_pool:
        try:
            custom_context = await get_custom_context(memory_pool)
        except Exception as e:
            logger.error(f"Failed to query custom context: {e}")
            
    llm = get_llm("small")
    prompt_template = load_prompt("supervisor.md")
    if not prompt_template:
        prompt_template = "Classify this question as either 'explain_schema' or 'generate_sql'. Question: {user_question}"
        
    prompt = prompt_template.format(user_question=user_question)
    if custom_context:
        prompt = f"{custom_context}\n\n{prompt}"
        
    try:
        response = await llm.ainvoke(prompt)
        decision = response.content.strip().lower()
        if "explain_schema" in decision:
            decision = "explain_schema"
        elif "execute_math" in decision:
            decision = "execute_math"
        else:
            decision = "generate_sql"
    except Exception as e:
        logger.error(f"Supervisor LLM invocation failed: {e}")
        decision = "generate_sql"
        
    logger.info(f"Supervisor decision: {decision}")
    return {**state, "supervisor_decision": decision, "custom_context": custom_context}
