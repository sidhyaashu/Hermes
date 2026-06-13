from app.core.security import validate_query_safety
from typing import Tuple, List

def check_query_safety(sql: str) -> Tuple[bool, List[str]]:
    """Wrapper around the validation function in security."""
    return validate_query_safety(sql)
