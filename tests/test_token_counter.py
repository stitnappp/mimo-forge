"""Tests for token counting utilities."""

from mimo_forge.utils.token_counter import estimate_tokens, truncate_to_tokens


def test_estimate_tokens():
    assert estimate_tokens("hello world") > 0
    assert estimate_tokens("") == 0
    assert estimate_tokens("a" * 300) == 100


def test_truncate_to_tokens():
    text = "x" * 1000
    truncated = truncate_to_tokens(text, 100)
    assert len(truncated) < len(text)
    assert truncated.endswith("[truncated]")


def test_truncate_short_text():
    text = "short"
    result = truncate_to_tokens(text, 1000)
    assert result == text
