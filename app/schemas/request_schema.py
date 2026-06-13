from pydantic import BaseModel
from typing import Optional, Any

class QueryRequest(BaseModel):
    question: str
    session_id: Optional[str] = None
    resolved_entity_fincode: Optional[int] = None
    resolved_entity_id: Optional[Any] = None
