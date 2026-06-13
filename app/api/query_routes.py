import uuid
from fastapi import APIRouter, HTTPException
from app.graph.workflow import app_graph
from app.core.database import get_memory_db_conn
from loguru import logger
from app.schemas.request_schema import QueryRequest
from app.schemas.response_schema import QueryResponse
from app.utils.prompts import get_chat_history, save_chat_message

router = APIRouter()

@router.post("/query", response_model=QueryResponse)
async def process_financial_query(request: QueryRequest):
    logger.info(f"Received question: {request.question}")
    
    # Establish or generate session id
    session_id = request.session_id or f"sess_{uuid.uuid4().hex[:8]}"
    
    memory_pool = await get_memory_db_conn()
    
    # Fetch compaction chat history window context (last 6 messages)
    chat_history = ""
    if memory_pool:
        try:
            chat_history = await get_chat_history(memory_pool, session_id, limit=6)
        except Exception as e:
            logger.error(f"Failed to fetch chat history: {e}")

    # Resolve identifier override (database-agnostic)
    resolved_entity_id = request.resolved_entity_id
    if resolved_entity_id is None and request.resolved_entity_fincode is not None:
        resolved_entity_id = request.resolved_entity_fincode

    initial_state = {
        "user_question": request.question,
        "intent": {},
        "required_tables": [],
        "required_columns": [],
        "schema_context": "",
        "sql_plan": {},
        "generated_sql": "",
        "validation_errors": [],
        "query_result": [],
        "final_answer": "",
        "retry_count": 0,
        "error_message": "",
        "supervisor_decision": "",
        "mapping_recommendations": {},
        "custom_context": "",
        "chat_history": chat_history,
        "resolved_entity_fincode": request.resolved_entity_fincode,
        "resolved_entity_id": resolved_entity_id,
        "ambiguous_entities": []
    }
    
    try:
        final_state = await app_graph.ainvoke(initial_state)
        
        ambiguous = final_state.get("ambiguous_entities", [])
        status = "ambiguous" if ambiguous else ("success" if not final_state.get("error_message") else "failed")
        
        # Save message histories
        if memory_pool:
            try:
                # Save user message
                await save_chat_message(memory_pool, session_id, "user", request.question)
                # Save assistant response
                await save_chat_message(memory_pool, session_id, "assistant", final_state.get("final_answer", ""))
            except Exception as e:
                logger.error(f"Failed to save chat message history: {e}")
                
            # Audit logging
            try:
                async with memory_pool.acquire() as conn:
                    await conn.execute("""
                        INSERT INTO agent_query_history 
                        (user_question, generated_sql, execution_status, error_message)
                        VALUES ($1, $2, $3, $4)
                    """, 
                    request.question, 
                    final_state.get("generated_sql", ""), 
                    status,
                    final_state.get("error_message", ""))
            except Exception as e:
                logger.error(f"Failed to execute audit logging: {e}")
                
        return QueryResponse(
            question=request.question,
            sql=final_state.get("generated_sql", ""),
            result=final_state.get("query_result", []),
            answer=final_state.get("final_answer", ""),
            status=status,
            options=ambiguous,
            session_id=session_id
        )
    except Exception as e:
        logger.exception("Graph execution crashed")
        raise HTTPException(status_code=500, detail=f"Internal Agent Error: {str(e)}")
