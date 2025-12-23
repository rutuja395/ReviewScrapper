"""Integration tests for complete workflows."""

import pytest
import sys
import os
from pydantic import BaseModel

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from smartagent import SmartAgent, AgentConfig


class SearchResult(BaseModel):
    """Schema for search results."""
    page_title: str
    has_search_box: bool


@pytest.mark.asyncio
@pytest.mark.slow
@pytest.mark.integration
async def test_complete_workflow_navigation_and_extraction(api_key):
    """Test complete workflow: navigate, interact, extract."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True,
        timeout=60000
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        
        # Step 1: Navigate
        await agent.go_to("https://www.wikipedia.org")
        
        # Step 2: Verify page loaded
        exists = await agent.exists("Wikipedia")
        assert exists is True
        
        # Step 3: Extract data
        data = await agent.scrape(
            "Extract the page title and check if there's a search box",
            schema=SearchResult
        )
        
        assert isinstance(data, dict)
        assert "page_title" in data
        
        # Step 4: Take screenshot
        await agent.screenshot("test_integration_screenshot.png")
        
    finally:
        await agent.stop()
        # Cleanup
        if os.path.exists("test_integration_screenshot.png"):
            os.remove("test_integration_screenshot.png")


@pytest.mark.asyncio
@pytest.mark.slow
@pytest.mark.integration
async def test_multi_page_workflow(api_key):
    """Test workflow across multiple pages."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True,
        timeout=60000
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        
        # Navigate to first page
        await agent.go_to("https://example.com")
        exists1 = await agent.exists("Example Domain")
        assert exists1 is True
        
        # Navigate to second page
        await agent.go_to("https://httpbin.org")
        exists2 = await agent.exists("httpbin")
        assert exists2 is True
        
    finally:
        await agent.stop()


@pytest.mark.asyncio
@pytest.mark.slow
@pytest.mark.integration
async def test_error_recovery(api_key):
    """Test agent can recover from errors."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True,
        timeout=60000,
        max_retries=3
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        await agent.go_to("https://example.com")
        
        # Try an action that might fail
        try:
            result = await agent.act("Click the non-existent button")
            # Should either succeed with retry or handle gracefully
            assert result is not None or result is False
        except Exception:
            # Errors should be handled gracefully
            pass
        
        # Agent should still be functional
        exists = await agent.exists("Example Domain")
        assert exists is True
        
    finally:
        await agent.stop()
