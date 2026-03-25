"""
LLM client — routes to OpenAI or Gemini based on LLM_PROVIDER in .env.
Usage:
    from app.core.llm_client import get_llm
    llm = get_llm()
    response = llm.invoke("Your prompt here")
"""
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from app.core.config import get_settings

settings = get_settings()


def get_llm(temperature: float = 0.2):
    if settings.llm_provider == "gemini":
        return ChatGoogleGenerativeAI(
            model="gemini-1.5-pro",
            google_api_key=settings.gemini_api_key,
            temperature=temperature,
        )
    return ChatOpenAI(
        model="gpt-4o",
        api_key=settings.openai_api_key,
        temperature=temperature,
    )
