import json
from loguru import logger
from app.schemas.agent_state import AgentState
from app.llm.client import get_llm
from app.config.config import settings
from app.utils.prompts import load_prompt

async def intent_parser_node(state: AgentState) -> AgentState:
    """
    Parses the user query to extract entities, metrics, and parameters.
    Uses conversational chat history and instructions, utilizing Chain-of-Thought (CoT) reasoning.
    """
    logger.info("Parsing query intent...")
    
    llm = get_llm("small")
    prompt_template = load_prompt("intent_parser.md")
    
    chat_history = state.get("chat_history", "")
    
    if not prompt_template:
        prompt_template = """
        You are the Intent Parser Agent. Analyze the user's question.
        Use the recent conversation history (if present) to resolve relative references (e.g. "its", "that company").
        
        {chat_history}
        
        User Question:
        "{user_question}"
        
        Perform a multi-reasoning thought process to identify the user's true intent (e.g. resolve pronouns, check metric names).
        Output a JSON ONLY in this format (no markdown blocks, no prefix):
        {{
            "reasoning_thought": "Explain your step-by-step logic in resolving pronouns/context",
            "entities": ["Company Name"],
            "metrics": ["EPS", "Market Cap"],
            "time_period": "latest",
            "parameters": {{"type": "consolidated"}}
        }}
        """
    prompt = prompt_template.format(user_question=state['user_question'], chat_history=chat_history)
    
    custom_context = state.get("custom_context", "")
    if custom_context:
        prompt = f"{custom_context}\n\n{prompt}"
        
    try:
        response = await llm.ainvoke(prompt)
        # Handle JSON parsing cleanup in case of LLM markdown blocks
        content = response.content.strip().strip("`").replace("json\n", "").replace("\n", " ")
        intent = json.loads(content)
    except Exception as e:
        logger.error(f"Intent Parser LLM invocation failed: {e}")
        intent = {"entities": [], "metrics": [], "time_period": None, "parameters": {}}
        
    return {**state, "intent": intent}
