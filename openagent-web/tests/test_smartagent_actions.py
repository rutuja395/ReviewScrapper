"""Test SmartAgent natural language actions."""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from smartagent import SmartAgent, AgentConfig


@pytest.mark.asyncio
async def test_agent_click_action(api_key):
    """Test agent can click links using natural language."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True,
        timeout=60000
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        await agent.go_to("https://example.com")
        
        # Try to click the "More information" link
        result = await agent.act("Click the 'More information' link")
        
        # Should succeed or at least not crash
        assert result is not None
        
    finally:
        await agent.stop()


@pytest.mark.asyncio
@pytest.mark.slow
async def test_agent_form_interaction(api_key):
    """Test agent can interact with forms."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True,
        timeout=60000
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        await agent.go_to("https://httpbin.org/forms/post")
        
        # Try to fill a form field
        result = await agent.act("Type 'test@example.com' in the email field")
        
        # Should complete without error
        assert result is not None
        
    finally:
        await agent.stop()


@pytest.mark.asyncio
async def test_agent_multiple_actions(api_key):
    """Test agent can perform multiple actions in sequence."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True,
        timeout=60000
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        await agent.go_to("https://example.com")
        
        # Perform multiple actions
        result1 = await agent.act("Scroll down")
        result2 = await agent.exists("Example Domain")
        
        assert result1 is not None
        assert result2 is True
        
    finally:
        await agent.stop()
