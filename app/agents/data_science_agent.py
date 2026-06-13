from app.schemas.agent_state import AgentState
from app.llm.client import get_llm
from app.tools.data_science_tool import execute_ds_code
from loguru import logger
import json
import uuid
import os

async def data_science_node(state: AgentState) -> AgentState:
    """
    Data Science Agent.
    Runs regression, forecasting, correlations, and plotting on SQL query results.
    Saves generated visualizations dynamically.
    """
    logger.info("Data Science Agent starting analysis...")
    query_result = state.get("query_result", [])
    user_question = state.get("user_question", "")
    
    if not query_result:
        logger.warning("No query results available for data science node.")
        return {**state, "final_answer": "No data returned to perform data science calculations on."}
        
    llm = get_llm("default")
    
    # Generate unique output plot id
    unique_plot_id = f"plot_{uuid.uuid4().hex[:8]}.png"
    
    prompt = f"""
    You are an expert Data Scientist and Python code generator.
    Your task is to write a Python script using pandas, numpy, scikit-learn, statsmodels, and matplotlib/seaborn 
    to perform statistical analysis, regression, forecasting, correlation, or visualization on the provided query data.
    
    Question:
    "{user_question}"
    
    Available Data Columns & Sample Structure:
    {json.dumps(query_result[:2], default=str)}
    
    Instructions:
    1. The query data is preloaded as a list of dictionaries in a global variable named `query_data`.
    2. Convert it into a Pandas DataFrame: `df = pd.DataFrame(query_data)`.
    3. Make sure to convert columns to numeric types or datetime types if necessary before calculation.
    4. Solve the user's question. For example, if they asked to forecast, use statsmodels or scikit-learn regression.
    5. Always create a high-quality visualization (chart, plot, line graph, scatter plot, etc.) using seaborn or matplotlib.
    6. Save the visualization plot to exactly this location: `outputs/{unique_plot_id}`.
    7. Define a local variable `plot_path = "outputs/{unique_plot_id}"` at the end of the script so it can be captured.
    8. Write print() statements to output the key metrics (e.g. R-squared value, coefficients, forecast projections, correlation matrix).
    9. Output ONLY the raw executable Python code. Do not include markdown code blocks, comments, or explanations.
    """
    
    try:
        response = await llm.ainvoke(prompt)
        code = response.content.strip().strip("`").replace("python\n", "").strip()
        
        logger.info(f"Generated Data Science Code:\n{code}")
        
        # Execute the code
        res = execute_ds_code(code, query_result)
        
        if res["status"] == "success":
            stdout_val = res["stdout"]
            
            # Format answer with markdown embedding the generated plot
            ans = f"### Data Science Analysis Results\n\n"
            if stdout_val:
                ans += f"**Key Findings & Statistics:**\n```text\n{stdout_val}\n```\n"
            
            # Check if plot was saved and is present
            target_plot_path = f"outputs/{unique_plot_id}"
            if os.path.exists(target_plot_path):
                # Format relative URL for frontend rendering
                ans += f"\n**Generated Visualization Plot:**\n\n"
                ans += f"![Data Science Plot](/outputs/{unique_plot_id})\n"
                
                # Copy to assets/outputs if absolute path required (handled relative by fastapi static mounting)
            else:
                logger.warning(f"Expected plot at {target_plot_path} was not created by the generated script.")
        else:
            logger.error(f"Data Science execution failed: {res.get('error')}")
            ans = f"I was unable to perform the requested data science modeling due to an execution error: {res.get('error')}"
    except Exception as e:
        logger.exception("Data Science Agent failed to process query")
        ans = f"Failed to execute data science analysis. Error: {str(e)}"
        
    return {**state, "final_answer": ans}
