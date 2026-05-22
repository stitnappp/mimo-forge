"""Token counting utilities."""

from __future__ import annotations

import json


def estimate_tokens(text: str) -> int:
    """Estimate token count (~4 chars per token for mixed content)."""
    return len(text) // 3


def truncate_to_tokens(text: str, max_tokens: int) -> str:
    """Truncate text to approximate token limit."""
    max_chars = max_tokens * 3
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n... [truncated]"


def format_token_report(usage: dict) -> str:
    """Format a token usage report."""
    return (
        f"\n{'='*50}\n"
        f"  Token Usage Report\n"
        f"{'='*50}\n"
        f"  Prompt tokens:    {usage['prompt_tokens']:>12,}\n"
        f"  Completion tokens: {usage['completion_tokens']:>11,}\n"
        f"  Total tokens:     {usage['total_tokens']:>12,}\n"
        f"  API calls:        {usage['total_calls']:>12}\n"
        f"  Avg latency:      {usage['avg_latency_ms']:>10.1f} ms\n"
        f"{'='*50}"
    )
