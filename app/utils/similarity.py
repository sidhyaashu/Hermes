import difflib
import asyncpg
from typing import List, Dict, Any

async def get_few_shot_examples(memory_pool: asyncpg.Pool, user_question: str) -> List[Dict[str, Any]]:
    """
    Fetches past successful queries from history and uses difflib SequenceMatcher
    to return the top 3 most textually similar templates.
    """
    if not memory_pool or not user_question:
        return []
        
    query = """
        SELECT user_question, generated_sql
        FROM agent_query_history
        WHERE execution_status = 'success' AND generated_sql IS NOT NULL AND generated_sql != ''
        ORDER BY id DESC
        LIMIT 30;
    """
    
    try:
        async with memory_pool.acquire() as conn:
            records = await conn.fetch(query)
            
        if not records:
            return []
            
        candidates = [dict(r) for r in records]
        
        # Calculate similarity scores
        scored_candidates = []
        for c in candidates:
            score = difflib.SequenceMatcher(None, user_question.lower(), c['user_question'].lower()).ratio()
            scored_candidates.append((score, c))
            
        # Sort by similarity score descending
        scored_candidates.sort(key=lambda x: x[0], reverse=True)
        
        # Return top 3 candidates
        top_examples = [item[1] for item in scored_candidates[:3]]
        return top_examples
    except Exception:
        # Gracefully handle any issues querying history
        return []
