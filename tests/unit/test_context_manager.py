from app.modules.conversations.context.context_manager import ContextManager


class WordTokenCounter:
    """One token per whitespace-separated word."""

    def count_text(self, text: str) -> int:
        return len(text.split())


def msg(role: str, content: str) -> dict:
    return {"role": role, "content": content}


def test_returns_all_messages_in_order_when_within_budget():
    manager = ContextManager(WordTokenCounter(), max_history_tokens=100)
    messages = [msg("user", "hi there"), msg("assistant", "hello")]

    assert manager.build_context(messages) == messages


def test_keeps_newest_messages_and_stops_at_budget():
    manager = ContextManager(WordTokenCounter(), max_history_tokens=5)
    messages = [
        msg("user", "one two three"),
        msg("assistant", "four five"),
        msg("user", "six seven"),
    ]

    assert manager.build_context(messages) == messages[1:]


def test_stops_at_first_message_that_does_not_fit():
    manager = ContextManager(WordTokenCounter(), max_history_tokens=4)
    messages = [
        msg("user", "a"),
        msg("assistant", "b c d e f"),
        msg("user", "g h"),
    ]

    # The oversized middle message ends selection; older "a" is not reached.
    assert manager.build_context(messages) == [messages[2]]


def test_empty_history_returns_empty_list():
    manager = ContextManager(WordTokenCounter(), max_history_tokens=10)

    assert manager.build_context([]) == []


def test_zero_budget_returns_empty_list():
    manager = ContextManager(WordTokenCounter(), max_history_tokens=0)

    assert manager.build_context([msg("user", "hello")]) == []


def test_does_not_mutate_input():
    manager = ContextManager(WordTokenCounter(), max_history_tokens=2)
    messages = [msg("user", "a b"), msg("assistant", "c d")]
    snapshot = list(messages)

    manager.build_context(messages)

    assert messages == snapshot


def test_short_conversation_is_kept_whole_and_chronological():
    manager = ContextManager(WordTokenCounter(), max_history_tokens=1_000)
    messages = [
        msg("user", "first"),
        msg("assistant", "second"),
        msg("user", "third"),
        msg("assistant", "fourth"),
    ]

    result = manager.build_context(messages)

    assert result == messages
    assert [m["content"] for m in result] == ["first", "second", "third", "fourth"]


def test_long_conversation_over_budget_keeps_newest_in_order():
    manager = ContextManager(WordTokenCounter(), max_history_tokens=10)
    messages = [
        msg("user" if i % 2 == 0 else "assistant", f"m{i} x") for i in range(20)
    ]

    result = manager.build_context(messages)

    # Each message costs 2 tokens, so exactly the last 5 fit.
    assert result == messages[-5:]
    assert sum(WordTokenCounter().count_text(m["content"]) for m in result) <= 10


def test_single_extremely_long_message_is_dropped_not_truncated():
    manager = ContextManager(WordTokenCounter(), max_history_tokens=50)
    huge = msg("user", " ".join(["word"] * 10_000))

    assert manager.build_context([huge]) == []


def test_extremely_long_newest_message_blocks_older_history():
    manager = ContextManager(WordTokenCounter(), max_history_tokens=50)
    messages = [
        msg("user", "small older"),
        msg("assistant", " ".join(["word"] * 10_000)),
    ]

    # History must stay contiguous: no gap-skipping to reach older messages.
    assert manager.build_context(messages) == []


def test_extremely_long_oldest_message_is_the_one_dropped():
    manager = ContextManager(WordTokenCounter(), max_history_tokens=50)
    messages = [
        msg("user", " ".join(["word"] * 10_000)),
        msg("assistant", "short reply"),
        msg("user", "short question"),
    ]

    assert manager.build_context(messages) == messages[1:]


def test_exact_budget_boundary_is_inclusive():
    manager = ContextManager(WordTokenCounter(), max_history_tokens=4)
    messages = [msg("user", "a b"), msg("assistant", "c d")]

    assert manager.build_context(messages) == messages


def test_works_with_real_token_counter():
    from app.modules.conversations.context.token_counter import TokenCounter

    manager = ContextManager(TokenCounter("gpt-4o"), max_history_tokens=20)
    messages = [
        msg("user", "Hello there, how are you doing today?"),
        msg("assistant", "Doing well, thanks for asking!"),
        msg("user", "Great."),
    ]

    result = manager.build_context(messages)

    assert result[-1] == messages[-1]
    assert result == messages[len(messages) - len(result):]
