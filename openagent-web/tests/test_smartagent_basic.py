"""Basic tests for SmartAgent."""

import pytest
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from smartagent import SmartAgent, AgentConfig


@pytest.mark.asyncio
async def test_agent_initialization(api_key):
    """Test agent can be initialized."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True
    )
    agent = SmartAgent(config)
    assert agent is not None
    assert agent.config.headless is True


@pytest.mark.asyncio
async def test_agent_start_stop(api_key):
    """Test agent can start and stop browser."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True
    )
    agent = SmartAgent(config)
    
    await agent.start()
    assert agent.browser.page is not None
    assert agent.intelligence is not None
    
    await agent.stop()


@pytest.mark.asyncio
async def test_agent_navigation(api_key, test_url):
    """Test agent can navigate to URL."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        await agent.go_to(test_url)
        
        # Verify navigation
        assert agent.page.url == test_url
        
    finally:
        await agent.stop()


@pytest.mark.asyncio
async def test_agent_exists_check(api_key, test_url):
    """Test agent can check if text exists."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        await agent.go_to(test_url)
        
        # Example.com has "Example Domain" text
        exists = await agent.exists("Example Domain")
        assert exists is True
        
        # This text should not exist
        not_exists = await agent.exists("This text definitely does not exist")
        assert not_exists is False
        
    finally:
        await agent.stop()


@pytest.mark.asyncio
async def test_agent_screenshot(api_key, test_url, tmp_path):
    """Test agent can take screenshots."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        await agent.go_to(test_url)
        
        screenshot_path = tmp_path / "test_screenshot.png"
        await agent.screenshot(str(screenshot_path))
        
        assert screenshot_path.exists()
        assert screenshot_path.stat().st_size > 0
        
    finally:
        await agent.stop()


@pytest.mark.asyncio
async def test_agent_without_start_raises_error(api_key):
    """Test that using agent without start() raises error."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True
    )
    agent = SmartAgent(config)
    
    with pytest.raises(RuntimeError, match="Agent not started"):
        await agent.go_to("https://example.com")
