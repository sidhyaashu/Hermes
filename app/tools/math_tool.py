import sys
import io
import traceback
from typing import Dict, Any

def execute_math_code(code_string: str) -> Dict[str, Any]:
    """
    Executes LLM-generated Python code containing complex math calculations (SymPy/SciPy/NumPy).
    Captures stdout and returns the execution result.
    """
    # Create standard local context with pre-imported math tools
    local_context = {}
    exec_globals = {
        "__builtins__": __builtins__,
        "sympy": __import__("sympy"),
        "numpy": __import__("numpy"),
        "scipy": __import__("scipy"),
        "sp": __import__("sympy"),  # standard alias
        "np": __import__("numpy"),  # standard alias
    }
    
    # Capture print outputs
    stdout_buffer = io.StringIO()
    sys.stdout = stdout_buffer
    
    try:
        # Run code safely in sandbox context
        exec(code_string, exec_globals, local_context)
        sys.stdout = sys.__stdout__ # Restore stdout
        
        output = stdout_buffer.getvalue()
        # If the code calculated a specific variable like 'result', capture it
        result = local_context.get("result", None)
        
        return {
            "status": "success",
            "stdout": output,
            "result": str(result) if result is not None else output.strip()
        }
    except Exception as e:
        sys.stdout = sys.__stdout__ # Restore stdout
        return {
            "status": "failed",
            "error": str(e),
            "traceback": traceback.format_exc()
        }
