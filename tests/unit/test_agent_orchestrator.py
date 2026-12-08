import pytest

from app.modules.agent.orchestrator import AgentOrchestrator


class FakeChatService:

    async def process_message(
        self, message: str, conversation_history=None
    ) -> str:
        return f"MAYA received: {message}"


@pytest.mark.asyncio
async def test_agent_graph_execution():

    orchestrator = AgentOrchestrator(
        FakeChatService()  # type: ignore[arg-type]
    )

    result = await orchestrator.process_message(
        "Hello MAYA"
    )

    assert result == "MAYA received: Hello MAYA"