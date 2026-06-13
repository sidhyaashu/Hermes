from app.schemas.agent_state import AgentState
from app.llm.client import get_llm
from app.tools.math_tool import execute_math_code
from loguru import logger
import json

async def math_agent_node(state: AgentState) -> AgentState:
    """
    Math Agent Node.
    Generates SymPy/NumPy code for the calculus/statistical/mathematical question,
    executes it using the math_tool, and sets the final answer.
    """
    logger.info("Math Agent generating and executing mathematical solution...")
    user_question = state.get("user_question", "")
    
    llm = get_llm("default")
    
    prompt = f"""
    You are an expert mathematician and Python code generator.
    Your task is to write a Python script using SymPy, NumPy, or SciPy to solve the following mathematical question:
    
    Question:
    "{user_question}"
    
    Instructions:
    1. If the question asks for calculus (differentiation, integration, limits), algebra, probability, statistics, distributions, or integration, use SymPy (imported as sympy or sp) or SciPy (scipy).
    2. Write the code so that the final answer is calculated and saved into a local variable named 'result'.
    3. If there are steps to print, you can use print() statements to show your steps, but ensure the final value is in 'result'.
    4. Output ONLY the raw executable Python code. Do not include markdown code blocks, comments, or explanations.
    """
    
    try:
        response = await llm.ainvoke(prompt)
        code = response.content.strip().strip("`").replace("python\n", "").strip()
        
        logger.info(f"Generated Math Code:\n{code}")
        
        # Execute the code
        res = execute_math_code(code)
        
        if res["status"] == "success":
            calc_val = res["result"]
            stdout_val = res["stdout"]
            
            # Build final answer
            ans = f"Calculated Result: **{calc_val}**\n"
            if stdout_val:
                ans += f"\n**Calculation Steps:**\n```text\n{stdout_val}\n```"
        else:
            logger.error(f"Math Code execution failed: {res.get('error')}")
            ans = f"I was unable to calculate the answer due to an execution error: {res.get('error')}"
    except Exception as e:
        logger.exception("Math Agent failed to process the request")
        ans = f"Failed to calculate the mathematical expression. Error: {str(e)}"
        
    return {**state, "final_answer": ans}
