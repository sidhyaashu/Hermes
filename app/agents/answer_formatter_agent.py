import json
from loguru import logger
from app.schemas.agent_state import AgentState
from app.llm.client import get_llm
from app.config.config import settings
from app.core.database import get_memory_db_conn
from app.utils.prompts import load_prompt
from app.memory.query_memory import save_query_history

async def answer_formatter_node(state: AgentState) -> AgentState:
    """
    Formats the query results into a markdown table and contextual answer.
    Saves the final result status to query execution history in memory DB.
    Also handles ambiguous entity selection outputs.
    """
    logger.info("Formatting final answer...")
    
    # Check if there are ambiguous entities that need human-in-the-loop selection
    ambiguous = state.get("ambiguous_entities", [])
    if ambiguous:
        logger.info(f"Formatting selection prompt for {len(ambiguous)} ambiguous entities.")
        options_list = []
        for idx, c in enumerate(ambiguous):
            # Find candidate name and ID fields dynamically
            name_key = next((k for k in c.keys() if 'name' in k.lower() or 'title' in k.lower() or 'label' in k.lower()), None)
            id_key = next((k for k in c.keys() if 'id' in k.lower() or 'code' in k.lower() or 'key' in k.lower() or 'symbol' in k.lower()), None)
            
            # Fallbacks if keys are not named conventionally
            if not name_key and c.keys():
                name_key = list(c.keys())[0]
            if not id_key and len(c.keys()) > 1:
                id_key = list(c.keys())[1]
                
            details_parts = []
            for k, v in c.items():
                if k != name_key and k != id_key:
                    details_parts.append(f"{k}: `{v}`")
            details_str = f" ({', '.join(details_parts)})" if details_parts else ""
            
            name_val = c.get(name_key, "Unknown") if name_key else "Unknown"
            id_val = f"Id: `{c.get(id_key)}`" if id_key else ""
            
            options_list.append(f"- **{idx+1}. {name_val}** ({id_val}){details_str}")
            
        options_text = "\n".join(options_list)
        msg = (
            f"I found multiple records matching your query. Please select one by specifying its identifier:\n\n"
            f"{options_text}\n\n"
            f"Simply reply with your question and the chosen identifier."
        )
        return {**state, "final_answer": msg}
        
    # Store query execution history in memory DB
    memory_pool = await get_memory_db_conn()
    if memory_pool:
        status = "failed" if state.get("error_message") else "success"
        await save_query_history(
            memory_pool=memory_pool,
            user_question=state['user_question'],
            generated_sql=state.get("generated_sql", ""),
            status=status,
            error_message=state.get("error_message", "")
        )

    # Bypassing SQL generation if supervisor routed directly to schema explanation
    if state.get("supervisor_decision") == "explain_schema":
        schema_context = state.get("schema_context", "No database structure found.")
        
        llm = get_llm("small")
        prompt = f"""
        Explain the structure of this database and answer the user's question:
        Question: "{state['user_question']}"
        
        Database Schema Catalog context:
        {schema_context}
        
        Provide a clean, user-friendly markdown explanation of the tables, columns, and how queries can be performed.
        """
        custom_context = state.get("custom_context", "")
        if custom_context:
            prompt = f"{custom_context}\n\n{prompt}"
            
        try:
            response = await llm.ainvoke(prompt)
            ans = response.content
        except Exception as e:
            logger.error(f"Schema explanation node failed: {e}")
            ans = f"Schema details: {schema_context}"
        return {**state, "final_answer": ans}

    if state.get("error_message") and not state.get("query_result"):
        return {**state, "final_answer": f"I was unable to retrieve the requested financial data. Error: {state['error_message']}"}

    # Format using LLM
    llm = get_llm("small")
    prompt_template = load_prompt("answer_formatter.md")
    
    intent = state.get("intent", {})
    obs = intent.get("reasoning_observations", "None")
    sc = intent.get("sc_notes", "")
    calcs = intent.get("calculations_performed", [])
    reasoning_summary = f"Observations: {obs}\nStandalone/Consolidated Notes: {sc}\nCalculations: {', '.join(calcs)}"
    
    if not prompt_template:
        prompt_template = """
        Given the user question:
        "{user_question}"
        
        And the SQL query result:
        {query_result}
        
        And the reasoning details:
        {financial_reasoning}
        
        Format a clean, professional financial answer. If data matches, output it in a markdown table.
        """
    prompt = prompt_template.format(
        user_question=state['user_question'],
        query_result=json.dumps(state['query_result'], default=str),
        financial_reasoning=reasoning_summary
    )
    custom_context = state.get("custom_context", "")
    if custom_context:
        prompt = f"{custom_context}\n\n{prompt}"
        
    try:
        response = await llm.ainvoke(prompt)
        ans = response.content
    except Exception as e:
        logger.error(f"Answer formatter failed: {e}")
        ans = f"Raw query results: {json.dumps(state['query_result'], default=str)}"
        
    # Auto-learn successful mappings for future reuse
    if memory_pool and state.get("generated_sql") and not state.get("error_message"):
        try:
            await auto_learn_query_mappings(state['user_question'], state['generated_sql'], memory_pool)
        except Exception as e:
            logger.error(f"Failed to execute dynamic auto-learning: {e}")

    return {**state, "final_answer": ans}

async def auto_learn_query_mappings(user_question: str, generated_sql: str, memory_pool):
    """
    Analyzes the user question and the successfully executed generated SQL query to extract
    term-to-column mappings, saving them to agent_financial_dictionary.
    """
    if not user_question or not generated_sql or not memory_pool:
        return
        
    llm = get_llm("small")
    prompt = f"""
    Given the user question and the successfully executed PostgreSQL query:
    
    Question: "{user_question}"
    SQL Query: "{generated_sql}"
    
    Identify if there are any specific business terms, metrics, or abbreviations in the question that mapped directly to column projections or tables in the query.
    For example, if the question asks for "ytd return" and the query selects "ytd_rt", then "ytd return" maps to the column "ytd_rt".
    
    Output ONLY a JSON list of dictionaries:
    [
        {{
            "term": "Standardized Term Name",
            "aliases": ["term alias 1", "term alias 2"],
            "meaning": "Brief explanation",
            "formula": "table_name.column_name or custom formula"
        }}
    ]
    Do not include any explanation or markdown formatting code fences. Generate ONLY raw JSON. If no clear mappings, return [].
    """
    try:
        response = await llm.ainvoke(prompt)
        content = response.content.strip().strip("`").replace("json\n", "").replace("\n", " ")
        terms = json.loads(content)
        
        async with memory_pool.acquire() as conn:
            for t in terms:
                # Insert or update in dictionary
                await conn.execute("""
                    INSERT INTO agent_financial_dictionary (term, aliases, meaning, formula, domain)
                    VALUES ($1, $2, $3, $4, $5)
                    ON CONFLICT (term) DO UPDATE 
                    SET aliases = EXCLUDED.aliases, 
                        meaning = EXCLUDED.meaning, 
                        formula = EXCLUDED.formula, 
                        domain = EXCLUDED.domain
                """, t['term'], t['aliases'], t.get('meaning'), t.get('formula'), 'general')
        logger.info(f"Dynamically learned {len(terms)} mappings from successful query: {user_question}")
    except Exception as e:
        logger.error(f"Failed to auto-learn mappings: {e}")
