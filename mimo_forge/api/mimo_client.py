"""Xiaomi MiMo API client with retry, token tracking, and streaming support."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import AsyncIterator

import httpx


@dataclass
class TokenUsage:
    """Track token consumption across calls."""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_calls: int = 0
    total_latency_ms: float = 0.0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    @property
    def avg_latency_ms(self) -> float:
        return self.total_latency_ms / max(self.total_calls, 1)

    def to_dict(self) -> dict:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "total_calls": self.total_calls,
            "avg_latency_ms": round(self.avg_latency_ms, 2),
        }


@dataclass
class MiMoConfig:
    """MiMo API configuration."""
    api_key: str
    base_url: str = "https://api.xiaomimimo.com/v1"
    model: str = "mimo-v2.5-pro"
    max_tokens: int = 8192
    temperature: float = 0.3
    max_retries: int = 3
    timeout: float = 120.0


class MiMoClient:
    """Async client for Xiaomi MiMo API with built-in token tracking."""

    def __init__(self, config: MiMoConfig) -> None:
        self.config = config
        self.usage = TokenUsage()
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.config.base_url,
                headers={
                    "Authorization": f"Bearer {self.config.api_key}",
                    "Content-Type": "application/json",
                },
                timeout=httpx.Timeout(self.config.timeout),
            )
        return self._client

    async def chat(
        self,
        messages: list[dict],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        system: str | None = None,
    ) -> str:
        """Send a chat completion request and return the response text."""
        if system:
            messages = [{"role": "system", "content": system}] + messages

        payload = {
            "model": model or self.config.model,
            "messages": messages,
            "temperature": temperature if temperature is not None else self.config.temperature,
            "max_tokens": max_tokens or self.config.max_tokens,
        }

        client = await self._get_client()

        for attempt in range(self.config.max_retries):
            try:
                start = time.monotonic()
                resp = await client.post("/chat/completions", json=payload)
                elapsed = (time.monotonic() - start) * 1000

                resp.raise_for_status()
                data = resp.json()

                usage = data.get("usage", {})
                self.usage.prompt_tokens += usage.get("prompt_tokens", 0)
                self.usage.completion_tokens += usage.get("completion_tokens", 0)
                self.usage.total_calls += 1
                self.usage.total_latency_ms += elapsed

                return data["choices"][0]["message"]["content"]

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429 and attempt < self.config.max_retries - 1:
                    wait = 2 ** attempt * 1.5
                    await asyncio.sleep(wait)
                    continue
                raise
            except httpx.ConnectError:
                if attempt < self.config.max_retries - 1:
                    await asyncio.sleep(2)
                    continue
                raise

        raise RuntimeError("Max retries exceeded")

    async def chat_stream(
        self,
        messages: list[dict],
        *,
        model: str | None = None,
        system: str | None = None,
    ) -> AsyncIterator[str]:
        """Stream a chat completion response token by token."""
        if system:
            messages = [{"role": "system", "content": system}] + messages

        payload = {
            "model": model or self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "stream": True,
        }

        client = await self._get_client()

        async with client.stream("POST", "/chat/completions", json=payload) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data = line[6:]
                if data.strip() == "[DONE]":
                    break
                try:
                    import json
                    chunk = json.loads(data)
                    delta = chunk["choices"][0].get("delta", {})
                    if "content" in delta:
                        yield delta["content"]
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()
