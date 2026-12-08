import uuid

import pytest
import pytest_asyncio

from app.main import app
from app.modules.agent.dependencies import get_agent_orchestrator, get_context_manager
from app.modules.conversations.context.context_manager import ContextManager


class FakeAgent:
    def __init__(self):
        self.calls = []

    async def process_message(self, message, conversation_history=None):
        self.calls.append((message, conversation_history))
        return f"echo: {message}"


@pytest.fixture
def fake_agent():
    agent = FakeAgent()
    app.dependency_overrides[get_agent_orchestrator] = lambda: agent
    yield agent
    app.dependency_overrides.pop(get_agent_orchestrator, None)


async def register_and_login(client, email):
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "MayaSecure123!"},
    )
    login = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "MayaSecure123!"},
    )
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest_asyncio.fixture
async def auth(client):
    return await register_and_login(client, "chat@example.com")


@pytest.mark.asyncio
async def test_chat_requires_auth(client, fake_agent):
    response = await client.post("/api/v1/chat", json={"message": "hi"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_chat_creates_then_continues_conversation(client, auth, fake_agent):
    first = await client.post(
        "/api/v1/chat", json={"message": "Hello"}, headers=auth
    )
    assert first.status_code == 200
    conversation_id = first.json()["conversation_id"]
    assert first.json()["response"] == "echo: Hello"

    second = await client.post(
        "/api/v1/chat",
        json={"message": "Again", "conversation_id": conversation_id},
        headers=auth,
    )
    assert second.status_code == 200
    assert second.json()["conversation_id"] == conversation_id

    # The second call sees the first exchange as history.
    assert fake_agent.calls[1][1] == [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "echo: Hello"},
    ]

    messages = await client.get(
        f"/api/v1/conversations/{conversation_id}/messages", headers=auth
    )
    assert [m["role"] for m in messages.json()] == [
        "user", "assistant", "user", "assistant",
    ]

    listing = await client.get("/api/v1/conversations", headers=auth)
    assert [c["id"] for c in listing.json()] == [conversation_id]


@pytest.mark.asyncio
async def test_unknown_conversation_is_404(client, auth, fake_agent):
    missing = str(uuid.uuid4())

    chat = await client.post(
        "/api/v1/chat",
        json={"message": "hi", "conversation_id": missing},
        headers=auth,
    )
    messages = await client.get(
        f"/api/v1/conversations/{missing}/messages", headers=auth
    )
    delete = await client.delete(
        f"/api/v1/conversations/{missing}", headers=auth
    )

    assert chat.status_code == messages.status_code == delete.status_code == 404


@pytest.mark.asyncio
async def test_users_cannot_access_each_others_conversations(client, auth, fake_agent):
    created = await client.post(
        "/api/v1/chat", json={"message": "private"}, headers=auth
    )
    conversation_id = created.json()["conversation_id"]
    other = await register_and_login(client, "other@example.com")

    assert (await client.get("/api/v1/conversations", headers=other)).json() == []
    assert (
        await client.get(
            f"/api/v1/conversations/{conversation_id}/messages", headers=other
        )
    ).status_code == 404
    assert (
        await client.delete(
            f"/api/v1/conversations/{conversation_id}", headers=other
        )
    ).status_code == 404


@pytest.mark.asyncio
async def test_delete_conversation(client, auth, fake_agent):
    created = await client.post(
        "/api/v1/chat", json={"message": "bye"}, headers=auth
    )
    conversation_id = created.json()["conversation_id"]

    delete = await client.delete(
        f"/api/v1/conversations/{conversation_id}", headers=auth
    )
    assert delete.status_code == 204

    listing = await client.get("/api/v1/conversations", headers=auth)
    assert listing.json() == []


@pytest.mark.asyncio
async def test_blank_conversation_id_starts_new_conversation(client, auth, fake_agent):
    response = await client.post(
        "/api/v1/chat",
        json={"message": "Hello", "conversation_id": ""},
        headers=auth,
    )

    assert response.status_code == 200
    assert response.json()["conversation_id"]


class WordTokenCounter:
    def count_text(self, text):
        return len(text.split())


@pytest.mark.asyncio
async def test_chat_trims_history_to_token_budget(client, auth, fake_agent):
    # Budget of 3 "tokens": only the newest short message fits.
    app.dependency_overrides[get_context_manager] = lambda: ContextManager(
        WordTokenCounter(), max_history_tokens=3
    )
    try:
        first = await client.post(
            "/api/v1/chat", json={"message": "one two three four"}, headers=auth
        )
        conversation_id = first.json()["conversation_id"]
        await client.post(
            "/api/v1/chat",
            json={"message": "next", "conversation_id": conversation_id},
            headers=auth,
        )
    finally:
        app.dependency_overrides.pop(get_context_manager, None)

    # History: user(4 words), assistant "echo: one two three four"(5 words).
    # Neither fits in 3 tokens, so nothing is sent as history.
    assert fake_agent.calls[1] == ("next", [])
