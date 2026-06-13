from typing import TypedDict, List, Dict, Any, Optional

class AgentState(TypedDict):
    user_question: str
    intent: Dict[str, Any]
    required_tables: List[str]
    required_columns: List[str]
    schema_context: str
    sql_plan: Dict[str, Any]
    generated_sql: str
    validation_errors: List[str]
    query_result: List[Dict[str, Any]]
    final_answer: str
    retry_count: int
    error_message: str
    supervisor_decision: str
    mapping_recommendations: Dict[str, Any]
    custom_context: str
    chat_history: str
    resolved_entity_fincode: Optional[int]
    resolved_entity_id: Optional[Any]
    ambiguous_entities: List[Dict[str, Any]]
