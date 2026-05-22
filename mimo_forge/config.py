"""Configuration management for MiMo Forge."""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from pydantic import BaseModel, Field


class AgentConfig(BaseModel):
    """Configuration for a single agent."""
    model: str = "mimo-v2.5-pro"
    temperature: float = 0.3
    max_tokens: int = 8192
    system_prompt_extra: str = ""


class PipelineConfig(BaseModel):
    """Pipeline orchestration settings."""
    max_concurrent_agents: int = 4
    enable_security_scan: bool = True
    enable_doc_generation: bool = True
    enable_test_generation: bool = True
    enable_perf_analysis: bool = True
    review_depth: str = "thorough"  # quick | standard | thorough


class AppConfig(BaseModel):
    """Root application configuration."""
    api_key: str = Field(default_factory=lambda: os.getenv("MIMO_API_KEY", ""))
    base_url: str = Field(
        default_factory=lambda: os.getenv("MIMO_BASE_URL", "https://api.xiaomimimo.com/v1")
    )
    default_model: str = "mimo-v2.5-pro"
    pipeline: PipelineConfig = Field(default_factory=PipelineConfig)
    agents: dict[str, AgentConfig] = Field(default_factory=dict)
    output_dir: str = ".mimo-forge/reports"

    def get_agent_config(self, agent_name: str) -> AgentConfig:
        return self.agents.get(agent_name, AgentConfig(model=self.default_model))


DEFAULT_CONFIG = """# MiMo Forge Configuration
api_key: ""  # Set via MIMO_API_KEY env var
base_url: "https://api.xiaomimimo.com/v1"
default_model: "mimo-v2.5-pro"

pipeline:
  max_concurrent_agents: 4
  enable_security_scan: true
  enable_doc_generation: true
  enable_test_generation: true
  enable_perf_analysis: true
  review_depth: "thorough"

agents:
  architect:
    model: "mimo-v2.5-pro"
    temperature: 0.2
    max_tokens: 12000
  reviewer:
    model: "mimo-v2.5-pro"
    temperature: 0.1
    max_tokens: 16000
  security:
    model: "mimo-v2.5-pro"
    temperature: 0.1
    max_tokens: 12000
  documenter:
    model: "mimo-v2.5-pro"
    temperature: 0.5
    max_tokens: 12000
  tester:
    model: "mimo-v2.5-pro"
    temperature: 0.3
    max_tokens: 16000
  optimizer:
    model: "mimo-v2.5-pro"
    temperature: 0.2
    max_tokens: 12000
"""


def load_config(path: str | Path = "mimo-forge.yaml") -> AppConfig:
    """Load configuration from YAML file, falling back to defaults."""
    p = Path(path)
    if p.exists():
        with open(p) as f:
            data = yaml.safe_load(f) or {}
        return AppConfig(**data)
    return AppConfig()


def init_config(path: str = "mimo-forge.yaml") -> Path:
    """Write default config file if it doesn't exist."""
    p = Path(path)
    if not p.exists():
        p.write_text(DEFAULT_CONFIG)
    return p
