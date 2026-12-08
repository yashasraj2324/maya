from functools import lru_cache

from fastapi import Request

from app.core.config import settings
from app.modules.agent.orchestrator import AgentOrchestrator
from app.modules.conversations.context.config import context_budget
from app.modules.conversations.context.context_manager import ContextManager
from app.modules.conversations.context.token_counter import TokenCounter


def get_agent_orchestrator(
    request: Request,
) -> AgentOrchestrator:

    return request.app.state.agent_orchestrator


@lru_cache
def get_context_manager() -> ContextManager:
    # Cached so the tiktoken encoder is loaded once per process.
    return ContextManager(
        TokenCounter(settings.AZURE_OPENAI_DEPLOYMENT),
        context_budget.conversation_history,
    )
