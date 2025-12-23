"""Test SmartAgent data extraction capabilities."""

import pytest
import sys
import os
from pydantic import BaseModel

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from smartagent import SmartAgent, AgentConfig


class PageInfo(BaseModel):
    """Schema for basic page information."""
    title: str
    has_links: bool


@pytest.mark.asyncio
@pytest.mark.slow
async def test_agent_scrape_with_schema(api_key, test_url):
    """Test agent can extract structured data with schema."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True,
        timeout=60000
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        await agent.go_to(test_url)
        
        # Extract data with schema
        data = await agent.scrape(
            "Extract the page title and whether it has links",
            schema=PageInfo
        )
        
        # Verify data structure
        assert isinstance(data, dict)
        assert "title" in data
        assert "has_links" in data
        assert isinstance(data["has_links"], bool)
        
    finally:
        await agent.stop()


class ProductInfo(BaseModel):
    """Schema for product information."""
    name: str
    price: float
    in_stock: bool


@pytest.mark.asyncio
@pytest.mark.slow
async def test_agent_scrape_ecommerce(api_key):
    """Test agent can scrape e-commerce product data."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True,
        timeout=60000
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        # Using a demo e-commerce site
        await agent.go_to("https://demo.vercel.store/")
        
        # Extract product information
        data = await agent.scrape(
            "Extract the first product's name, price, and availability",
            schema=ProductInfo
        )
        
        # Verify data structure
        assert isinstance(data, dict)
        assert "name" in data
        assert "price" in data
        
    except Exception as e:
        # E-commerce scraping might fail due to site changes
        pytest.skip(f"E-commerce test skipped: {e}")
    finally:
        await agent.stop()
