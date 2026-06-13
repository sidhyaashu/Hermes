from fastapi import APIRouter, HTTPException, UploadFile, File
from app.core.database import get_memory_db_conn
from app.utils.pdf import extract_text_from_pdf
from app.llm.client import get_llm
from loguru import logger
from pydantic import BaseModel
import json

router = APIRouter()

class InstructionRequest(BaseModel):
    instructions: str

async def parse_and_save_dictionary_terms(text: str, pool):
    """
    Parses guidelines text using LLM to extract glossary terms and database mappings,
    then saves them to the agent_financial_dictionary in the memory database.
    """
    if not text or not pool:
        return
        
    llm = get_llm("small")
    prompt = f"""
    Analyze the following database metadata or user guidelines text.
    Extract any business terms, abbreviations, synonyms, meanings, or column mapping formulas described in it.
    
    Guidelines Text:
    ---
    {text}
    ---
    
    Output ONLY a JSON list of dictionaries formatted exactly as follows:
    [
        {{
            "term": "Term Name",
            "aliases": ["alias1", "alias2"],
            "meaning": "Brief explanation of the term",
            "formula": "Optional mathematical calculation formula or mapped database column, if specified",
            "domain": "Optional business domain name"
        }}
    ]
    Do not include any explanation or markdown formatting code fences. Generate ONLY raw JSON.
    """
    try:
        response = await llm.ainvoke(prompt)
        content = response.content.strip().strip("`").replace("json\n", "").replace("\n", " ")
        terms = json.loads(content)
        
        async with pool.acquire() as conn:
            for t in terms:
                # Insert or update in dictionary
                await conn.execute("""
                    INSERT INTO agent_financial_dictionary (term, aliases, meaning, formula, domain)
                    VALUES ($1, $2, $3, $4, $5)
                    ON CONFLICT (term) DO UPDATE 
                    SET aliases = EXCLUDED.aliases, 
                        meaning = EXCLUDED.meaning, 
                        formula = EXCLUDED.formula, 
                        domain = EXCLUDED.domain
                """, t['term'], t['aliases'], t.get('meaning'), t.get('formula'), t.get('domain', 'general'))
        logger.info(f"Dynamically learned {len(terms)} semantic dictionary terms from instructions.")
    except Exception as e:
        logger.error(f"Failed to parse and save dictionary terms: {e}")

@router.post("/instructions")
async def save_instructions(request: InstructionRequest):
    pool = await get_memory_db_conn()
    if not pool:
        raise HTTPException(status_code=500, detail="Memory database pool not initialized.")
    try:
        async with pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO agent_custom_context (key, value, updated_at)
                VALUES ($1, $2, CURRENT_TIMESTAMP)
                ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, updated_at = CURRENT_TIMESTAMP
            """, "user_instructions", request.instructions)
        
        # Extract terms in the background
        await parse_and_save_dictionary_terms(request.instructions, pool)
        
        return {"status": "success", "message": "Instructions saved and semantic terms updated successfully"}
    except Exception as e:
        logger.exception("Failed to save instructions")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):
    pool = await get_memory_db_conn()
    if not pool:
        raise HTTPException(status_code=500, detail="Memory database pool not initialized.")
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        
    try:
        pdf_bytes = await file.read()
        extracted_text = extract_text_from_pdf(pdf_bytes)
        
        async with pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO agent_custom_context (key, value, updated_at)
                VALUES ($1, $2, CURRENT_TIMESTAMP)
                ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, updated_at = CURRENT_TIMESTAMP
            """, "pdf_context", extracted_text)
            
        # Extract terms in the background
        await parse_and_save_dictionary_terms(extracted_text, pool)
        
        return {"status": "success", "message": f"Successfully parsed {file.filename}, cached context, and learned dictionary terms."}
    except Exception as e:
        logger.exception("PDF parsing and ingestion failed")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/instructions")
async def get_instructions():
    pool = await get_memory_db_conn()
    if not pool:
        raise HTTPException(status_code=500, detail="Memory database pool not initialized.")
    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch("SELECT key, value, updated_at FROM agent_custom_context")
            result = {}
            for r in rows:
                result[r['key']] = {
                    "value": r['value'],
                    "updated_at": r['updated_at'].isoformat()
                }
            return result
    except Exception as e:
        logger.exception("Failed to fetch instructions")
        raise HTTPException(status_code=500, detail=str(e))
