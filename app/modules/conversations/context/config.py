from dataclasses import dataclass


@dataclass(frozen=True)
class ContextBudget:
    """Token budget for one LLM request. Adjust to the configured model's context window."""

    system_instructions: int = 1_000
    conversation_history: int = 4_000
    current_user_message: int = 1_000
    response_reserve: int = 2_000
    safety_margin: int = 1_000

    @property
    def total(self) -> int:
        return (
            self.system_instructions
            + self.conversation_history
            + self.current_user_message
            + self.response_reserve
            + self.safety_margin
        )


context_budget = ContextBudget()
