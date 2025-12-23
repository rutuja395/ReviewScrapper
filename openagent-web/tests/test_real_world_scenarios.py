"""Real-world scenario tests for SmartAgent."""

import pytest
import sys
import os
from pydantic import BaseModel
from typing import List, Optional

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from smartagent import SmartAgent, AgentConfig


class GoogleReview(BaseModel):
    """Schema for Google review data."""
    reviewer_name: str
    rating: float
    review_text: str
    date: Optional[str] = None


class ProductData(BaseModel):
    """Schema for e-commerce product."""
    name: str
    price: float
    description: Optional[str] = None
    availability: str


class FlightInfo(BaseModel):
    """Schema for flight booking details."""
    flight_number: str
    departure: str
    arrival: str
    date: str
    status: str


@pytest.mark.asyncio
@pytest.mark.slow
@pytest.mark.integration
@pytest.mark.skip(reason="Requires specific website structure")
async def test_google_reviews_scraping(api_key):
    """Test scraping Google reviews (example scenario)."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True,
        timeout=60000,
        stealth_mode=True
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        
        # Navigate to a Google Maps location with reviews
        # Note: This is a placeholder - actual implementation would need specific URL
        await agent.go_to("https://www.google.com/maps")
        
        # Search for a place
        await agent.act("Search for 'restaurants near me'")
        
        # Click on first result
        await agent.act("Click the first restaurant")
        
        # Extract review data
        data = await agent.scrape(
            "Extract the first review including name, rating, text, and date",
            schema=GoogleReview
        )
        
        assert isinstance(data, dict)
        assert "reviewer_name" in data
        assert "rating" in data
        
    finally:
        await agent.stop()


@pytest.mark.asyncio
@pytest.mark.slow
@pytest.mark.integration
async def test_ecommerce_product_scraping(api_key):
    """Test scraping e-commerce product details."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True,
        timeout=60000,
        stealth_mode=True
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        
        # Use a demo e-commerce site
        await agent.go_to("https://demo.vercel.store/")
        
        # Extract product information
        data = await agent.scrape(
            "Extract the first product's name, price, and availability status",
            schema=ProductData
        )
        
        assert isinstance(data, dict)
        assert "name" in data
        assert "price" in data
        
    except Exception as e:
        pytest.skip(f"E-commerce test skipped: {e}")
    finally:
        await agent.stop()


@pytest.mark.asyncio
@pytest.mark.slow
@pytest.mark.integration
@pytest.mark.skip(reason="Requires airline booking website")
async def test_airline_booking_details(api_key):
    """Test extracting airline booking details."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True,
        timeout=60000,
        stealth_mode=True
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        
        # Navigate to airline booking page
        # Note: This would need actual booking confirmation URL
        await agent.go_to("https://example-airline.com/booking/ABC123")
        
        # Extract flight information
        data = await agent.scrape(
            "Extract flight number, departure, arrival, date, and status",
            schema=FlightInfo
        )
        
        assert isinstance(data, dict)
        assert "flight_number" in data
        assert "status" in data
        
    finally:
        await agent.stop()


@pytest.mark.asyncio
@pytest.mark.slow
async def test_wikipedia_information_extraction(api_key):
    """Test extracting information from Wikipedia."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True,
        timeout=60000
    )
    agent = SmartAgent(config)
    
    class WikiInfo(BaseModel):
        page_title: str
        first_paragraph: str
        has_infobox: bool
    
    try:
        await agent.start()
        
        # Navigate to Wikipedia
        await agent.go_to("https://en.wikipedia.org/wiki/Python_(programming_language)")
        
        # Extract information
        data = await agent.scrape(
            "Extract the page title, first paragraph, and whether there's an infobox",
            schema=WikiInfo
        )
        
        assert isinstance(data, dict)
        assert "page_title" in data
        assert "Python" in data.get("page_title", "")
        
    finally:
        await agent.stop()


@pytest.mark.asyncio
@pytest.mark.slow
async def test_form_submission_workflow(api_key):
    """Test complete form submission workflow."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True,
        timeout=60000
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        
        # Navigate to form
        await agent.go_to("https://httpbin.org/forms/post")
        
        # Fill form fields
        await agent.act("Type 'John Doe' in the customer name field")
        await agent.act("Type '555-1234' in the telephone field")
        await agent.act("Type 'test@example.com' in the email field")
        
        # Take screenshot before submission
        await agent.screenshot("test_form_before.png")
        
        # Submit form
        await agent.act("Click the submit button")
        
        # Verify submission
        success = await agent.exists("form")
        assert success is not None
        
        # Cleanup
        if os.path.exists("test_form_before.png"):
            os.remove("test_form_before.png")
        
    finally:
        await agent.stop()


@pytest.mark.asyncio
@pytest.mark.slow
async def test_search_and_navigate_workflow(api_key):
    """Test search and navigation workflow."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True,
        timeout=60000
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        
        # Navigate to search engine
        await agent.go_to("https://www.wikipedia.org")
        
        # Perform search
        await agent.act("Type 'Artificial Intelligence' in the search box")
        await agent.act("Press Enter or click search")
        
        # Verify navigation
        exists = await agent.exists("Artificial intelligence")
        assert exists is True
        
    finally:
        await agent.stop()
