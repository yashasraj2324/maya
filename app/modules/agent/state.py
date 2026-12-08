from typing import TypedDict


class AgentState(TypedDict):
    user_message: str
    conversation_history: list[dict[str, str]]
    response: str