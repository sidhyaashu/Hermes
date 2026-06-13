from langchain_openai import ChatOpenAI
from app.config.config import settings

def get_llm(model_type: str = "default"):
    """
    Returns an OpenAI-compatible ChatOpenAI client directed at OpenRouter.
    Routes model depending on context (cheap parser, heavy generator).
    """
    model_map = {
        "default": settings.OPENROUTER_MODEL,
        "small": settings.OPENROUTER_SMALL_MODEL,
        "reasoning": settings.OPENROUTER_REASONING_MODEL
    }
    selected_model = model_map.get(model_type, settings.OPENROUTER_MODEL)
    
    return ChatOpenAI(
        model=selected_model,
        openai_api_key=settings.OPENROUTER_API_KEY,
        openai_api_base=settings.OPENROUTER_BASE_URL,
        temperature=0.0,
        max_tokens=2048,
        default_headers={"HTTP-Referer": "https://github.com/google/deepmind", "X-Title": "Financial DB Multi-Agent"}
    )
