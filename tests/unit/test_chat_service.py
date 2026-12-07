import pytest

from app.modules.agent.chat_service import ChatService


class FakeLLMProvider:

    async def generate(self, system_prompt, user_message):
        return "Hello! I'm MAYA."


@pytest.mark.asyncio
async def test_chat_service():
    service = ChatService(FakeLLMProvider())

    response = await service.process_message("Hello MAYA")

    assert response == "Hello! I'm MAYA."