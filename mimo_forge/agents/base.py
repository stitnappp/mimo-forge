"""Base agent class for all MiMo Forge agents."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from mimo_forge.api.mimo_client import MiMoClient
from mimo_forge.config import AgentConfig


@dataclass
class AgentResult:
    """Result from an agent execution."""
    agent_name: str
    output: str
    findings: list[dict[str, Any]] = field(default_factory=list)
    score: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    tokens_used: int = 0

    def to_dict(self) -> dict:
        return {
            "agent": self.agent_name,
            "output": self.output,
            "findings": self.findings,
            "score": self.score,
            "metadata": self.metadata,
            "tokens_used": self.tokens_used,
        }


class BaseAgent(ABC):
    """Abstract base class for all agents."""

    name: str = "base"
    description: str = ""

    def __init__(self, client: MiMoClient, config: AgentConfig) -> None:
        self.client = client
        self.config = config

    @abstractmethod
    async def execute(self, context: dict[str, Any]) -> AgentResult:
        """Execute the agent with the given context."""
        ...

    async def _call_llm(
        self, messages: list[dict], system: str | None = None
    ) -> str:
        """Make an LLM call with the agent's configuration."""
        return await self.client.chat(
            messages=messages,
            model=self.config.model,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
            system=system,
        )

    def _build_system_prompt(self) -> str:
        """Build the system prompt for this agent."""
        base = f"You are {self.name}, a specialized AI agent. {self.description}"
        if self.config.system_prompt_extra:
            base += f"\n\n{self.config.system_prompt_extra}"
        return base
