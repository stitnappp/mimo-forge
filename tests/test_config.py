"""Tests for configuration loading."""

from mimo_forge.config import AppConfig, AgentConfig, PipelineConfig


def test_default_config():
    config = AppConfig(api_key="test-key")
    assert config.default_model == "mimo-v2.5-pro"
    assert config.pipeline.max_concurrent_agents == 4
    assert config.pipeline.review_depth == "thorough"


def test_agent_config_fallback():
    config = AppConfig(api_key="test-key")
    agent_cfg = config.get_agent_config("nonexistent")
    assert agent_cfg.model == "mimo-v2.5-pro"
    assert agent_cfg.temperature == 0.3


def test_custom_agent_config():
    config = AppConfig(
        api_key="test-key",
        agents={"reviewer": AgentConfig(model="custom-model", temperature=0.1)},
    )
    assert config.get_agent_config("reviewer").model == "custom-model"
    assert config.get_agent_config("reviewer").temperature == 0.1
