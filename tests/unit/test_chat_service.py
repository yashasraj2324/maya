import pytest

from app.modules.agent.chat_service import ChatService


class FakeLLMProvider:

    def __init__(self):
        self.messages = None

    async def generate(self, system_prompt, messages):
        self.messages = messages
        return "Hello! I'm MAYA."


@pytest.mark.asyncio
async def test_chat_service():
    service = ChatService(FakeLLMProvider())

    response = await service.process_message("Hello MAYA")

    assert response == "Hello! I'm MAYA."


@pytest.mark.asyncio
async def test_chat_service_sends_history_then_user_message():
    provider = FakeLLMProvider()
    service = ChatService(provider)
    history = [
        {"role": "user", "content": "My name is Sam."},
        {"role": "assistant", "content": "Nice to meet you, Sam!"},
    ]

    await service.process_message("What is my name?", history)

    assert provider.messages == [
        *history,
        {"role": "user", "content": "What is my name?"},
    ]
    assert len(history) == 2
