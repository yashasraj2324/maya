from collections.abc import Sequence

from app.infrastructure.llm.interfaces import ChatMessage
from app.modules.conversations.context.token_counter import TokenCounter


class ContextManager:
    """Selects the newest conversation messages that fit a token budget."""

    def __init__(self, token_counter: TokenCounter, max_history_tokens: int):
        self.token_counter = token_counter
        self.max_history_tokens = max_history_tokens

    def build_context(self, messages: Sequence[ChatMessage]) -> list[ChatMessage]:
        selected: list[ChatMessage] = []
        used_tokens = 0

        # Walk from the newest message backwards and stop at the first
        # message that would exceed the budget, so history stays contiguous.
        for message in reversed(messages):
            tokens = self.token_counter.count_text(message["content"])

            if used_tokens + tokens > self.max_history_tokens:
                break

            selected.append(message)
            used_tokens += tokens

        return list(reversed(selected))
