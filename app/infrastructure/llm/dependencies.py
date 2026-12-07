from fastapi import Request

from app.infrastructure.llm.interfaces import LLMProvider


def get_llm_provider(request: Request) -> LLMProvider:
    return request.app.state.llm_provider