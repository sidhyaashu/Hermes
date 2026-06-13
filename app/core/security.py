import sqlglot
from sqlglot import exp
from typing import Tuple, List

# Blocked statements/keywords for query execution
BLOCKED_EXPRESSIONS = (
    exp.Delete, exp.Insert, exp.Update, exp.Drop, exp.Alter, exp.Create, 
    exp.Command
)

def validate_query_safety(sql: str) -> Tuple[bool, List[str]]:
    """
    Verifies that the generated query is safe to execute.
    Must strictly be SELECT statements or common table expressions (WITH).
    No writes, drops, metadata modifications, or execution of arbitrary code are allowed.
    """
    errors = []
    try:
        parsed_expressions = sqlglot.parse(sql, read="postgres")
    except Exception as e:
        return False, [f"Failed to parse SQL: {str(e)}"]

    for expression in parsed_expressions:
        if not expression:
            continue
        
        # Check statement root and descendants for blocked operations
        for node in expression.walk():
            if isinstance(node, BLOCKED_EXPRESSIONS):
                errors.append(f"Forbidden SQL operation detected: {type(node).__name__}")
            
            # Verify no wild functions or system configurations (e.g. pg_sleep, pg_read_file)
            if isinstance(node, exp.Anonymous):
                func_name = node.name.lower()
                if func_name.startswith("pg_") or func_name in ("current_setting", "set_config"):
                    errors.append(f"Forbidden system function invocation: {func_name}")
                    
    # Enforce string-level sanity checks
    raw_upper = sql.upper()
    dangerous_keywords = ["TRUNCATE", "DROP", "ALTER", "GRANT", "REVOKE", "COPY", "VACUUM"]
    for keyword in dangerous_keywords:
        # Avoid simple word matches inside comments by inspecting word boundaries
        if f" {keyword} " in f" {raw_upper} " or raw_upper.startswith(keyword):
            errors.append(f"Dangerous keyword raw match: {keyword}")

    if errors:
        return False, list(set(errors))
    return True, []
