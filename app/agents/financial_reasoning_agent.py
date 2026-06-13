import json
from loguru import logger
from app.schemas.agent_state import AgentState
from app.llm.client import get_llm
from app.config.config import settings
from app.utils.prompts import load_prompt

async def financial_reasoning_node(state: AgentState) -> AgentState:
    """
    Financial Reasoning Agent.
    Analyzes raw SQL query results and calculates missing formulas or deduces implications.
    """
    logger.info("Financial Reasoning Agent analyzing results...")
    
    query_result = state.get("query_result", [])
    if not query_result:
        return state
        
    # 1. Dynamic LLM Reasoning handles database-agnostic computations.
                
    # 2. LLM Reasoning
    llm = get_llm("default")
    prompt_template = load_prompt("financial_reasoning.md")
    if not prompt_template:
        prompt_template = "Analyze these query results: {query_result} for question: {user_question}"
        
    prompt = prompt_template.format(
        user_question=state['user_question'],
        intent_json=json.dumps(state['intent']),
        query_result=json.dumps(query_result, default=str)
    )
    
    custom_context = state.get("custom_context", "")
    if custom_context:
        prompt = f"{custom_context}\n\n{prompt}"
        
    try:
        response = await llm.ainvoke(prompt)
        content = response.content.strip().strip("`").replace("json\n", "").replace("\n", " ")
        reasoning_data = json.loads(content)
        
        # Extract processed results and observations
        processed_result = reasoning_data.get("processed_result", query_result)
        observations = reasoning_data.get("key_observations", "")
        sc_notes = reasoning_data.get("standalone_consolidated_notes", "")
        
        # Enrich intent with observations for answer formatter
        intent = state.get("intent", {})
        intent["reasoning_observations"] = observations
        intent["sc_notes"] = sc_notes
        intent["calculations_performed"] = reasoning_data.get("calculations_performed", [])
        
        return {
            **state,
            "query_result": processed_result,
            "intent": intent
        }
    except Exception as e:
        logger.error(f"Financial Reasoning LLM failed: {e}")
        return state
