import os

def load_prompt(filename: str) -> str:
    """Reads a markdown or text prompt file from the app/prompts directory."""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    app_dir = os.path.dirname(current_dir)
    prompts_dir = os.path.join(app_dir, "prompts")
    path = os.path.join(prompts_dir, filename)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return ""

async def get_custom_context(memory_pool) -> str:
    """Queries agent_custom_context in memory DB and aggregates guidelines."""
    if not memory_pool:
        return ""
    async with memory_pool.acquire() as conn:
        rows = await conn.fetch("SELECT key, value FROM agent_custom_context")
        parts = []
        for r in rows:
            if r['key'] == 'user_instructions':
                parts.append(f"### CUSTOM SYSTEM INSTRUCTIONS:\n{r['value']}")
            elif r['key'] == 'pdf_context':
                parts.append(f"### UPLOADED PDF GUIDELINES & DOCUMENTATION:\n{r['value']}")
        return "\n\n".join(parts)

async def get_chat_history(memory_pool, session_id: str, limit: int = 6) -> str:
    """Retrieves last N messages for the session verbatim for dialog compaction."""
    if not memory_pool or not session_id:
        return ""
    async with memory_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT role, content 
            FROM agent_chat_memory 
            WHERE session_id = $1 
            ORDER BY created_at DESC 
            LIMIT $2
        """, session_id, limit)
        
    if not rows:
        return ""
        
    # Reverse to keep chronological order
    chat_turns = []
    for r in reversed(rows):
        role_label = "User" if r['role'] == "user" else "Assistant"
        chat_turns.append(f"{role_label}: {r['content']}")
        
    return "### RECENT CONVERSATION HISTORY (Chat Context):\n" + "\n".join(chat_turns)

async def save_chat_message(memory_pool, session_id: str, role: str, content: str):
    """Saves a conversation message in the database."""
    if not memory_pool or not session_id or not content:
        return
    async with memory_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO agent_chat_memory (session_id, role, content)
            VALUES ($1, $2, $3)
        """, session_id, role, content)
