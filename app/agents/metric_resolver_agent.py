from app.schemas.agent_state import AgentState
from app.core.database import get_memory_db_conn
from app.tools.financial_tools import resolve_metric_name
from loguru import logger

async def metric_resolver_node(state: AgentState) -> AgentState:
    """
    Examines the intent extracted by the IntentParser.
    For any metrics found, it attempts to resolve them against the agent_financial_dictionary.
    Enriches the intent with resolved metric concepts and formulas.
    """
    intent = state.get("intent", {})
    metrics = intent.get("metrics", [])
    
    if not metrics:
        return state
        
    memory_pool = await get_memory_db_conn()
    if not memory_pool:
        logger.error("Memory DB pool not available for MetricResolver.")
        return state
        
    resolved_metrics = []
    
    for metric in metrics:
        logger.info(f"Attempting to resolve metric: {metric}")
        match = await resolve_metric_name(memory_pool, metric)
        if match:
            resolved_metrics.append(match)
            logger.info(f"Resolved metric {metric} to standard term: {match['term']}")
        else:
            logger.warning(f"Could not resolve metric: {metric} in dictionary.")
            # Keep the raw metric name as fallback
            resolved_metrics.append({"term": metric, "meaning": "Unknown", "formula": None})
            
    # Enrich the intent with resolved metrics
    intent["resolved_metrics"] = resolved_metrics
    return {**state, "intent": intent}
