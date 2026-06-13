from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class QueryResponse(BaseModel):
    question: str
    sql: Optional[str] = ""
    result: Optional[List[Dict[str, Any]]] = []
    answer: str
    status: str = "success"
    options: Optional[List[Dict[str, Any]]] = []
    session_id: Optional[str] = None
