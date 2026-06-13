from app.schemas.agent_state import AgentState
from app.core.database import get_target_db_conn, get_memory_db_conn
from app.memory.schema_memory import get_schema_context
from app.llm.client import get_llm
from app.core.security import validate_query_safety
from loguru import logger
import json

async def company_resolver_node(state: AgentState) -> AgentState:
    """
    Examines the intent extracted by the IntentParser.
    Resolves company/entity names dynamically using schema catalog context and LLM-generated search queries.
    If multiple records are matched, it flags them as ambiguous for HITL selection.
    """
    intent = state.get("intent", {})
    entities = intent.get("entities", [])
    # Check either resolved_entity_id or legacy resolved_entity_fincode
    resolved_entity_id = state.get("resolved_entity_id") or state.get("resolved_entity_fincode")
    
    target_pool = await get_target_db_conn()
    memory_pool = await get_memory_db_conn()
    if not target_pool or not memory_pool:
        logger.error("DB connection pool not available for CompanyResolver.")
        return state
        
    schema_context = await get_schema_context(memory_pool, limit=50)
    llm = get_llm("small")
    
    resolved_companies = []
    ambiguous_entities = []
    
    # 1. Override using selection if user resolved the ambiguity in this turn
    if resolved_entity_id is not None:
        logger.info(f"User resolved entity directly with id: {resolved_entity_id}")
        
        prompt = f"""
        You are an expert SQL generator.
        Given the target database schema catalog context:
        {schema_context}

        Write a simple, safe PostgreSQL SELECT statement to retrieve the full row from the entity/company/lookup table matching the unique identifier/key '{resolved_entity_id}'.
        Identify which table represents the core business entities/companies/products.
        Ensure you cast or format the identifier '{resolved_entity_id}' in the WHERE clause appropriately (e.g. if the key is a numeric ID or fincode, compare it as a number; if it is a string/symbol, compare it as a string).
        
        Do not include any explanation, code fences (like ```sql), or markdown blocks. Generate ONLY the executable SQL query.
        """
        
        try:
            response = await llm.ainvoke(prompt)
            sql = response.content.strip().strip("`").replace("sql\n", "").strip()
            
            is_safe, safety_errors = validate_query_safety(sql)
            if not is_safe:
                logger.error(f"Generated lookup query is unsafe: {safety_errors}")
            else:
                async with target_pool.acquire() as conn:
                    record = await conn.fetchrow(sql)
                    if record:
                        match = dict(record)
                        resolved_companies.append(match)
                        intent["resolved_companies"] = resolved_companies
                        return {
                            **state, 
                            "intent": intent, 
                            "ambiguous_entities": [], 
                            "resolved_entity_fincode": None,
                            "resolved_entity_id": None
                        }
        except Exception as e:
            logger.error(f"Dynamic entity lookup failed: {e}")
            
    if not entities:
        return {**state, "ambiguous_entities": []}
        
    # 2. Process fuzzy lookup searches
    for entity in entities:
        logger.info(f"Attempting to resolve entity: {entity}")
        
        prompt = f"""
        You are an expert SQL generator.
        Given the target database schema catalog context:
        {schema_context}

        Write a simple, safe PostgreSQL SELECT statement to search for records matching the entity search term '{entity}'.
        
        Identify the core lookup table (e.g. companies, company_master, products, customers) and identify its primary name/label/symbol columns.
        Perform a case-insensitive search (using ILIKE with fuzzy wildcards like %{entity}%) on those name or label columns.
        Select all columns or the key identification and name columns of that table.
        LIMIT the query results to at most 5.
        
        Do not include any explanation, code fences (like ```sql), or markdown blocks. Generate ONLY the executable SQL query.
        """
        
        try:
            response = await llm.ainvoke(prompt)
            sql = response.content.strip().strip("`").replace("sql\n", "").strip()
            
            is_safe, safety_errors = validate_query_safety(sql)
            if not is_safe:
                logger.error(f"Generated search query is unsafe: {safety_errors}")
                continue
                
            async with target_pool.acquire() as conn:
                records = await conn.fetch(sql)
                matches = [dict(r) for r in records]
                
            if len(matches) == 1:
                resolved_companies.append(matches[0])
                logger.info(f"Resolved {entity} to match: {matches[0]}")
            elif len(matches) > 1:
                logger.warning(f"Ambiguous matches ({len(matches)}) found for entity: {entity}")
                ambiguous_entities.extend(matches)
            else:
                logger.warning(f"No match found for entity: {entity}")
        except Exception as e:
            logger.error(f"Dynamic entity search failed for {entity}: {e}")
            
    # Enrich state
    intent["resolved_companies"] = resolved_companies
    return {
        **state, 
        "intent": intent, 
        "ambiguous_entities": ambiguous_entities
    }
