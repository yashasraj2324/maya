from typing import TypedDict

from app.infrastructure.llm.interfaces import ChatMessage


class AgentState(TypedDict):
    user_message: str
    conversation_history: list[ChatMessage]
    response: str