import sys
import io
import traceback
import os
import matplotlib
# Force matplotlib to use a non-interactive backend (Agg) to run headlessly
matplotlib.use('Agg')
from typing import Dict, Any, List

def execute_ds_code(code_string: str, query_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Executes LLM-generated Python code containing data science operations.
    Exposes the query_data as `query_data` in globals, and guarantees the output directory exists.
    """
    # Ensure outputs directory exists
    os.makedirs("outputs", exist_ok=True)
    
    local_context = {}
    exec_globals = {
        "__builtins__": __builtins__,
        "pandas": __import__("pandas"),
        "pd": __import__("pandas"),
        "numpy": __import__("numpy"),
        "np": __import__("numpy"),
        "matplotlib": matplotlib,
        "plt": __import__("matplotlib.pyplot").pyplot,
        "sns": __import__("seaborn"),
        "statsmodels": __import__("statsmodels.api"),
        "sm": __import__("statsmodels.api"),
        "query_data": query_data
    }
    
    # Capture standard output logs
    stdout_buffer = io.StringIO()
    sys.stdout = stdout_buffer
    
    try:
        exec(code_string, exec_globals, local_context)
        sys.stdout = sys.__stdout__ # Restore
        
        output = stdout_buffer.getvalue()
        result_val = local_context.get("result", None)
        plot_path = local_context.get("plot_path", None)
        
        return {
            "status": "success",
            "stdout": output,
            "result": str(result_val) if result_val is not None else output.strip(),
            "plot_path": plot_path
        }
    except Exception as e:
        sys.stdout = sys.__stdout__ # Restore
        return {
            "status": "failed",
            "error": str(e),
            "traceback": traceback.format_exc()
        }
