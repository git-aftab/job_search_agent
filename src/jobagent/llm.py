from __future__ import annotations

from typing import TYPE_CHECKING

from langchain_core.language_models.chat_models import BaseChatModel

from jobagent.config import LLM_API_KEY, LLM_MODEL, LLM_PROVIDER, LLM_TEMPERATURE

if TYPE_CHECKING:
    from pydantic import BaseModel

_llm_instance: BaseChatModel | None = None


def get_llm() -> BaseChatModel:
    global _llm_instance
    if _llm_instance is not None:
        return _llm_instance

    _llm_instance = _build_llm()
    return _llm_instance


def _build_llm() -> BaseChatModel:
    if LLM_PROVIDER == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=LLM_MODEL,
            api_key=LLM_API_KEY,
            temperature=LLM_TEMPERATURE,
        )

    if LLM_PROVIDER == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=LLM_MODEL,
            api_key=LLM_API_KEY,
            temperature=LLM_TEMPERATURE,
        )

    if LLM_PROVIDER == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=LLM_MODEL,
            api_key=LLM_API_KEY,
            temperature=LLM_TEMPERATURE,
        )

    raise ValueError(f"Unknown LLM_PROVIDER: {LLM_PROVIDER}")


def complete(prompt: str) -> str:
    """Plain text completion — backward compatible."""
    llm = get_llm()
    response = llm.invoke(prompt)
    return str(response.content)


def complete_structured(prompt: str, output_schema: type[BaseModel]) -> BaseModel:
    """Structured output — returns a validated Pydantic model."""
    llm = get_llm()
    structured_llm = llm.with_structured_output(output_schema)
    return structured_llm.invoke(prompt)


def reset_llm() -> None:
    """Reset cached LLM instance (useful for tests)."""
    global _llm_instance
    _llm_instance = None
