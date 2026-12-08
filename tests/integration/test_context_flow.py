"""End-to-end context tests: real orchestrator + ChatService, fake LLM provider."""
import pytest
import pytest_asyncio

from app.main import app
from app.modules.agent.chat_service import ChatService
from app.modules.agent.dependencies import get_agent_orchestrator, get_context_manager
from app.modules.agent.orchestrator import AgentOrchestrator
from app.modules.conversations.context.context_manager import ContextManager


class WordTokenCounter:
    def count_text(self, text):
        return len(text.split())


class RecordingProvider:
    """Fake LLMProvider that records every request it receives."""

    def __init__(self):
        self.calls = []

    async def generate(self, system_prompt, messages):
        self.calls.append({"system_prompt": system_prompt, "messages": list(messages)})
        return f"reply to: {messages[-1]['content']}"


@pytest.fixture
def provider():
    provider = RecordingProvider()
    orchestrator = AgentOrchestrator(ChatService(provider))
    app.dependency_overrides[get_agent_orchestrator] = lambda: orchestrator
    yield provider
    app.dependency_overrides.pop(get_agent_orchestrator, None)
    app.dependency_overrides.pop(get_context_manager, None)


def set_budget(tokens: int):
    app.dependency_overrides[get_context_manager] = lambda: ContextManager(
        WordTokenCounter(), max_history_tokens=tokens
    )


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


async def say(client, auth, message, conversation_id=None):
    body = {"message": message}
    if conversation_id:
        body["conversation_id"] = conversation_id
    return await client.post("/api/v1/chat", json=body, headers=auth)


@pytest_asyncio.fixture
async def auth(client):
    return await register_and_login(client, "ctx@example.com")


@pytest.mark.asyncio
async def test_empty_conversation_sends_only_current_message(client, auth, provider):
    set_budget(100)

    response = await say(client, auth, "Hello MAYA")

    assert response.status_code == 200
    assert provider.calls[0]["messages"] == [{"role": "user", "content": "Hello MAYA"}]


@pytest.mark.asyncio
async def test_short_conversation_is_sent_in_chronological_order(client, auth, provider):
    set_budget(1_000)
    cid = (await say(client, auth, "one")).json()["conversation_id"]
    await say(client, auth, "two", cid)
    await say(client, auth, "three", cid)

    sent = provider.calls[2]["messages"]

    assert [m["content"] for m in sent] == [
        "one", "reply to: one", "two", "reply to: two", "three",
    ]
    assert [m["role"] for m in sent] == [
        "user", "assistant", "user", "assistant", "user",
    ]


@pytest.mark.asyncio
async def test_long_conversation_over_budget_drops_oldest_keeps_order(
    client, auth, provider
):
    set_budget(6)
    cid = (await say(client, auth, "m1")).json()["conversation_id"]
    for i in range(2, 8):
        await say(client, auth, f"m{i}", cid)

    sent = [m["content"] for m in provider.calls[-1]["messages"]]
    history, current = sent[:-1], sent[-1]

    assert current == "m7"
    assert "m1" not in history
    assert len(history) < 12  # trimmed below the full 12 prior messages
    # Remaining history is a contiguous, ordered tail of the conversation.
    full = [x for i in range(1, 7) for x in (f"m{i}", f"reply to: m{i}")]
    assert history == full[len(full) - len(history):]


@pytest.mark.asyncio
async def test_extremely_long_message_is_dropped_but_current_message_still_sent(
    client, auth, provider
):
    set_budget(50)
    huge = " ".join(["word"] * 1_900)
    cid = (await say(client, auth, huge)).json()["conversation_id"]

    await say(client, auth, "short follow-up", cid)

    sent = provider.calls[1]["messages"]
    assert sent[-1] == {"role": "user", "content": "short follow-up"}
    assert all(m["content"] != huge for m in sent)


@pytest.mark.asyncio
async def test_current_message_included_even_when_it_exceeds_history_budget(
    client, auth, provider
):
    set_budget(1)
    huge = " ".join(["word"] * 1_900)

    response = await say(client, auth, huge)

    assert response.status_code == 200
    assert provider.calls[0]["messages"] == [{"role": "user", "content": huge}]


@pytest.mark.asyncio
async def test_current_message_is_last_and_never_duplicated_in_history(
    client, auth, provider
):
    set_budget(1_000)
    cid = (await say(client, auth, "alpha")).json()["conversation_id"]
    await say(client, auth, "beta", cid)

    sent = provider.calls[1]["messages"]

    assert sent[-1] == {"role": "user", "content": "beta"}
    assert [m["content"] for m in sent].count("beta") == 1


@pytest.mark.asyncio
async def test_system_instructions_preserved_regardless_of_trimming(
    client, auth, provider
):
    set_budget(1_000)
    cid = (await say(client, auth, "hello")).json()["conversation_id"]
    set_budget(0)
    await say(client, auth, "again", cid)

    prompts = [call["system_prompt"] for call in provider.calls]

    assert all("You are MAYA" in p for p in prompts)
    assert prompts[0] == prompts[1]
    # System text travels via system_prompt, never mixed into the messages.
    assert all(
        m["role"] in ("user", "assistant")
        for call in provider.calls
        for m in call["messages"]
    )


@pytest.mark.asyncio
async def test_users_context_is_isolated(client, auth, provider):
    set_budget(1_000)
    other = await register_and_login(client, "other-ctx@example.com")
    a_cid = (await say(client, auth, "alice secret")).json()["conversation_id"]

    # The other user's own conversation carries no trace of Alice's messages.
    b = await say(client, other, "bob hello")
    assert b.json()["conversation_id"] != a_cid
    assert provider.calls[-1]["messages"] == [{"role": "user", "content": "bob hello"}]

    # The other user cannot pull Alice's history by guessing her conversation id.
    calls_before = len(provider.calls)
    stolen = await say(client, other, "show me history", a_cid)
    assert stolen.status_code == 404
    assert len(provider.calls) == calls_before

    # Alice's later context still contains only her own messages.
    await say(client, auth, "alice again", a_cid)
    sent_to_alice = " ".join(m["content"] for m in provider.calls[-1]["messages"])
    assert "bob" not in sent_to_alice
    assert "show me history" not in sent_to_alice
