from langgraph.graph import StateGraph, END
from app.schemas.agent_state import AgentState
from app.agents.supervisor_agent import supervisor_node
from app.agents.intent_parser_agent import intent_parser_node
from app.agents.db_explorer_agent import schema_memory_node
from app.agents.financial_mapper_agent import financial_mapper_node
from app.agents.sql_planner_agent import sql_planner_node
from app.agents.sql_generator_agent import sql_generator_node
from app.agents.sql_validator_agent import sql_validator_node
from app.agents.query_executor_agent import sql_executor_node
from app.agents.result_validator_agent import result_validator_node
from app.agents.query_repair_agent import query_repair_node
from app.agents.financial_reasoning_agent import financial_reasoning_node
from app.agents.answer_formatter_agent import answer_formatter_node
from app.agents.company_resolver_agent import company_resolver_node
from app.agents.metric_resolver_agent import metric_resolver_node
from app.agents.math_agent import math_agent_node
from app.agents.data_science_agent import data_science_node

def build_workflow():
    workflow = StateGraph(AgentState)
    
    # Register graph nodes
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("intent_parser", intent_parser_node)
    workflow.add_node("company_resolver", company_resolver_node)
    workflow.add_node("metric_resolver", metric_resolver_node)
    workflow.add_node("schema_memory", schema_memory_node)
    workflow.add_node("financial_mapper", financial_mapper_node)
    workflow.add_node("sql_planner", sql_planner_node)
    workflow.add_node("sql_generator", sql_generator_node)
    workflow.add_node("sql_validator", sql_validator_node)
    workflow.add_node("sql_executor", sql_executor_node)
    workflow.add_node("result_validator", result_validator_node)
    workflow.add_node("query_repair", query_repair_node)
    workflow.add_node("financial_reasoning", financial_reasoning_node)
    workflow.add_node("answer_formatter", answer_formatter_node)
    workflow.add_node("math_agent", math_agent_node)
    workflow.add_node("data_science_agent", data_science_node)
    
    # Define entry point
    workflow.set_entry_point("supervisor")
    
    # 1. Routing decision from Supervisor
    def route_from_supervisor(state: AgentState):
        decision = state.get("supervisor_decision", "generate_sql")
        if decision == "explain_schema":
            return "answer_formatter"
        elif decision == "execute_math":
            return "math_agent"
        return "intent_parser"
        
    workflow.add_conditional_edges(
        "supervisor",
        route_from_supervisor,
        {
            "answer_formatter": "answer_formatter",
            "math_agent": "math_agent",
            "intent_parser": "intent_parser"
        }
    )
    
    # 2. Main analytical path
    workflow.add_edge("intent_parser", "company_resolver")
    
    def route_from_resolver(state: AgentState):
        if state.get("ambiguous_entities"):
            return "answer_formatter"
        return "metric_resolver"
        
    workflow.add_conditional_edges(
        "company_resolver",
        route_from_resolver,
        {
            "answer_formatter": "answer_formatter",
            "metric_resolver": "metric_resolver"
        }
    )
    workflow.add_edge("metric_resolver", "schema_memory")
    workflow.add_edge("schema_memory", "financial_mapper")
    workflow.add_edge("financial_mapper", "sql_planner")
    workflow.add_edge("sql_planner", "sql_generator")
    workflow.add_edge("sql_generator", "sql_validator")
    
    # 3. Validation routing
    def route_after_validation(state: AgentState):
        if state.get("validation_errors"):
            if state.get("retry_count", 0) < 2:
                return "query_repair"
            return "answer_formatter"
        return "sql_executor"
        
    workflow.add_conditional_edges(
        "sql_validator",
        route_after_validation,
        {
            "query_repair": "query_repair",
            "sql_executor": "sql_executor",
            "answer_formatter": "answer_formatter"
        }
    )
    
    workflow.add_edge("sql_executor", "result_validator")
    
    # 4. Routing after execution and result checks
    def route_after_execution(state: AgentState):
        if state.get("error_message") or state.get("validation_errors"):
            if state.get("retry_count", 0) < 2:
                return "query_repair"
            return "answer_formatter"
            
        user_question = state.get("user_question", "").lower()
        ds_keywords = ("plot", "forecast", "regression", "correlate", "correlation", "chart", "scatter", "histogram", "seaborn", "predict")
        if any(kw in user_question for kw in ds_keywords):
            return "data_science_agent"
            
        return "financial_reasoning"
        
    workflow.add_conditional_edges(
        "result_validator",
        route_after_execution,
        {
            "query_repair": "query_repair",
            "answer_formatter": "answer_formatter",
            "financial_reasoning": "financial_reasoning",
            "data_science_agent": "data_science_agent"
        }
    )
    
    workflow.add_edge("query_repair", "sql_validator")
    workflow.add_edge("financial_reasoning", "answer_formatter")
    workflow.add_edge("math_agent", END)
    workflow.add_edge("data_science_agent", END)
    workflow.add_edge("answer_formatter", END)
    
    return workflow.compile()

app_graph = build_workflow()
