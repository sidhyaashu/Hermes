from fastapi import APIRouter, HTTPException
from app.agents.table_profiler_agent import run_table_profiler
from app.agents.relationship_agent import run_relationship_discovery
from loguru import logger

router = APIRouter()

@router.post("/profile/deep-columns")
async def trigger_deep_column_profiling():
    """
    Manually triggers the TableProfilerAgent to extract deep statistics 
    (null percentage, distinct counts) and infer semantics for unprofiled columns.
    """
    try:
        result = await run_table_profiler()
        return result
    except Exception as e:
        logger.exception("Deep column profiling failed")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/profile/relationships")
async def trigger_relationship_discovery():
    """
    Manually triggers the RelationshipDiscoveryAgent to infer foreign keys 
    and relationships between tables based on shared identifiers.
    """
    try:
        result = await run_relationship_discovery()
        return result
    except Exception as e:
        logger.exception("Relationship discovery failed")
        raise HTTPException(status_code=500, detail=str(e))
