from pydantic import BaseModel
from typing import Dict, Any, Optional

class TableMetadata(BaseModel):
    table_name: str
    row_count: Optional[int] = None
    table_type: Optional[str] = None
    description: Optional[str] = None

class ColumnMetadata(BaseModel):
    table_name: str
    column_name: str
    data_type: str
    is_nullable: bool = True
    description: Optional[str] = None
