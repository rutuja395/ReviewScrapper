"""Basic tests for OpenAgent (MVP implementation)."""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from openagent.agent import OpenAgent


@pytest.mark.asyncio
async def test_openagent_initialization():
    """Test OpenAgent can be initialized."""
    agent = OpenAgent(headless=True)
    assert agent is not None
    assert agent.headless is True


@pytest.mark.asyncio
async def test_openagent_start_stop(api_key):
    """Test OpenAgent can start and stop browser."""
    agent = OpenAgent(headless=True)
    
    await agent.start()
    assert agent.page is not None
    assert agent.browser is not None
    
    await agent.stop()


@pytest.mark.asyncio
async def test_openagent_navigation(api_key, test_url):
    """Test OpenAgent can navigate to URL."""
    agent = OpenAgent(headless=True)
    
    try:
        await agent.start()
        await agent.page.goto(test_url)
        
        # Verify navigation
        assert agent.page.url == test_url
        
    finally:
        await agent.stop()


@pytest.mark.asyncio
@pytest.mark.slow
async def test_openagent_extract_data(api_key, test_url):
    """Test OpenAgent can extract data from page."""
    agent = OpenAgent(headless=True)
    
    try:
        await agent.start()
        await agent.page.goto(test_url)
        
        # Extract data
        data = await agent.extract_data("Extract the page title and main heading")
        
        # Verify data is returned
        assert isinstance(data, dict)
        assert len(data) > 0
        
    finally:
        await agent.stop()


@pytest.mark.asyncio
@pytest.mark.slow
async def test_openagent_act_goal(api_key):
    """Test OpenAgent can execute a goal."""
    agent = OpenAgent(headless=True)
    
    try:
        await agent.start()
        await agent.page.goto("https://example.com")
        
        # Execute a simple goal
        result = await agent.act("Find and click the 'More information' link", max_steps=5)
        
        # Should complete without crashing
        assert result is not None
        
    finally:
        await agent.stop()
