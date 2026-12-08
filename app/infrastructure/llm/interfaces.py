from collections.abc import Sequence
from typing import Protocol, TypedDict


class ChatMessage(TypedDict):
    role: str
    content: str


class LLMProvider(Protocol):

    async def generate(
        self,
        system_prompt: str,
        messages: Sequence[ChatMessage],
    ) -> str:
        ...
