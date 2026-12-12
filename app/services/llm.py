from functools import lru_cache

from langchain_google_genai import (
    ChatGoogleGenerativeAI,
)

from app.config import settings


@lru_cache(maxsize=1)
def get_llm() -> ChatGoogleGenerativeAI:
    """Create and reuse the configured LLM client."""

    if not settings.GOOGLE_API_KEY:
        raise ValueError(
            "GOOGLE_API_KEY is missing. "
            "Please configure your .env file."
        )

    return ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=0,
        timeout=30,
        max_retries=2,
    )