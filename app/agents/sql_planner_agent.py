import json
from loguru import logger
from app.schemas.agent_state import AgentState
from app.llm.client import get_llm
from app.config.config import settings
from app.utils.prompts import load_prompt

async def sql_planner_node(state: AgentState) -> AgentState:
    """
    SQL Planner Agent.
    Outlines the execution plan and joins for complex SQL queries before generator code compiles it.
    """
    logger.info("SQL Planner Agent outlining plans...")
    
    # 2. LLM Planner
    llm = get_llm("reasoning")
    prompt_template = load_prompt("sql_planner.md")
    if not prompt_template:
        prompt_template = "Plan a query. Query: {user_question}, Mappings: {mapping_recs}, Schema: {schema_context}"
        
    prompt = prompt_template.format(
        user_question=state['user_question'],
        intent_json=json.dumps(state['intent']),
        mapping_recs=json.dumps(state.get('mapping_recommendations', {})),
        schema_context=state.get('schema_context', '')
    )
    
    # Load few shot templates
    few_shots_str = ""
    try:
        from app.core.database import get_memory_db_conn
        from app.utils.similarity import get_few_shot_examples
        memory_pool = await get_memory_db_conn()
        if memory_pool:
            few_shots = await get_few_shot_examples(memory_pool, state['user_question'])
            if few_shots:
                examples = []
                for idx, shot in enumerate(few_shots):
                    examples.append(f"Example {idx+1}:\nQuestion: \"{shot['user_question']}\"\nPlan-SQL: \"{shot['generated_sql']}\"")
                few_shots_str = "\n## FEW-SHOT HISTORY EXAMPLES\n" + "\n\n".join(examples)
    except Exception as e:
        logger.error(f"Failed to load few shot examples: {e}")

    custom_context = state.get("custom_context", "")
    if custom_context:
        prompt = f"{custom_context}\n\n{prompt}"
    if few_shots_str:
        prompt = f"{prompt}\n\n{few_shots_str}"
        
    try:
        response = await llm.ainvoke(prompt)
        content = response.content.strip().strip("`").replace("json\n", "").replace("\n", " ")
        plan = json.loads(content)
    except Exception as e:
        logger.error(f"SQL Planner Agent failed: {e}")
        plan = {"tables": [], "joins": [], "select": [], "filters": [], "limit": 100}
        
    logger.info(f"Generated SQL Plan: {plan}")
    return {**state, "sql_plan": plan}
