"""Test configuration management."""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from smartagent import AgentConfig


def test_config_defaults():
    """Test default configuration values."""
    config = AgentConfig()
    
    assert config.headless is True
    assert config.stealth_mode is True
    assert config.llm_provider == "openai"
    assert config.llm_model == "gpt-4o-mini"
    assert config.viewport_width == 1280
    assert config.viewport_height == 800
    assert config.timeout == 30000
    assert config.max_retries == 3


def test_config_custom_values():
    """Test custom configuration values."""
    config = AgentConfig(
        headless=False,
        stealth_mode=False,
        llm_model="gpt-4",
        viewport_width=1920,
        viewport_height=1080,
        timeout=60000,
        max_retries=5
    )
    
    assert config.headless is False
    assert config.stealth_mode is False
    assert config.llm_model == "gpt-4"
    assert config.viewport_width == 1920
    assert config.viewport_height == 1080
    assert config.timeout == 60000
    assert config.max_retries == 5


def test_config_user_agents():
    """Test user agent configuration."""
    config = AgentConfig()
    
    assert isinstance(config.user_agents, list)
    assert len(config.user_agents) > 0
    assert all(isinstance(ua, str) for ua in config.user_agents)


def test_config_with_proxy():
    """Test proxy configuration."""
    config = AgentConfig(proxy="http://user:pass@proxy.example.com:8080")
    
    assert config.proxy == "http://user:pass@proxy.example.com:8080"


def test_config_with_api_key():
    """Test API key configuration."""
    config = AgentConfig(llm_api_key="test-key-123")
    
    assert config.llm_api_key == "test-key-123"
