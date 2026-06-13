import json
from loguru import logger
from app.schemas.agent_state import AgentState
from app.llm.client import get_llm
from app.config.config import settings
from app.utils.prompts import load_prompt

async def sql_generator_node(state: AgentState) -> AgentState:
    """
    Generates a PostgreSQL SELECT statement based on user question, intent, schema context, and SQL plan.
    Uses LLM with fallback mock SQL query if OpenRouter is disabled.
    """
    logger.info("Generating target SQL query...")
    
    llm = get_llm("reasoning")
    prompt_template = load_prompt("sql_generator.md")
    if not prompt_template:
        prompt_template = """
        Given the SQL plan, generate a safe SELECT query.
        Plan: {sql_plan}
        Schema context: {schema_context}
        User question: "{user_question}"
        Intent: {intent}
        
        Output SQL ONLY.
        """
    prompt = prompt_template.format(
        sql_plan=json.dumps(state.get('sql_plan', {})),
        schema_context=state['schema_context'],
        user_question=state['user_question'],
        intent=json.dumps(state['intent'])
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
        sql = response.content.strip().strip("`").replace("sql\n", "").replace("\n", " ")
        if sql.startswith("SELECT") or sql.startswith("WITH") or sql.startswith("select") or sql.startswith("with"):
            pass
        else:
            # Clean up potential LLM prefix
            if "SELECT" in sql:
                sql = "SELECT" + sql.split("SELECT", 1)[1]
            elif "WITH" in sql:
                sql = "WITH" + sql.split("WITH", 1)[1]
    except Exception as e:
        logger.error(f"SQL Generator failed: {e}")
        sql = ""
        
    return {**state, "generated_sql": sql}
