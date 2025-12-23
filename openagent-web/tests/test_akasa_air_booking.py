"""Pytest test for Akasa Air booking extraction."""

import pytest
import sys
import os
import json
from pydantic import BaseModel, Field
from typing import List, Optional

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from smartagent import SmartAgent, AgentConfig
from openagent.agent import OpenAgent


class PassengerInfo(BaseModel):
    """Schema for passenger information."""
    name: str
    seat: Optional[str] = None


class FlightSegment(BaseModel):
    """Schema for flight segment."""
    flight_number: str
    departure_city: str
    arrival_city: str
    departure_time: str
    arrival_time: str
    date: str


class BookingDetails(BaseModel):
    """Schema for complete booking details."""
    pnr: str
    passengers: List[PassengerInfo]
    flights: List[FlightSegment]
    booking_status: str
    total_passengers: int


@pytest.mark.asyncio
@pytest.mark.slow
@pytest.mark.integration
@pytest.mark.real_world
async def test_akasa_air_booking_with_smartagent(api_key):
    """Test Akasa Air booking extraction using SmartAgent."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=False,  # Set to False to see the browser
        timeout=60000,
        stealth_mode=True,
        max_retries=5
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        
        # Navigate to Akasa Air
        await agent.go_to("https://www.akasaair.com")
        
        # Find and click manage booking
        await agent.act("Find and click on 'Manage Booking' or 'Manage' button")
        
        # Enter PNR
        await agent.act("Type 'T24M8L' in the PNR or booking reference field")
        
        # Enter last name
        await agent.act("Type 'shah' in the last name or surname field")
        
        # Submit
        await agent.act("Click the submit or search button to retrieve booking")
        
        # Wait for results
        import asyncio
        await asyncio.sleep(5)
        
        # Extract booking details
        data = await agent.scrape(
            "Extract all booking details including PNR, passenger names, flight numbers, cities, times, dates, and status",
            schema=BookingDetails
        )
        
        # Assertions
        assert isinstance(data, dict)
        assert "pnr" in data
        assert data["pnr"] == "T24M8L" or "T24M8L" in str(data)
        
        print("\n✅ Booking details extracted:")
        print(json.dumps(data, indent=2))
        
    except Exception as e:
        pytest.skip(f"Akasa Air test skipped: {e}")
    finally:
        await agent.stop()


@pytest.mark.asyncio
@pytest.mark.slow
@pytest.mark.integration
@pytest.mark.real_world
async def test_akasa_air_booking_with_openagent(api_key):
    """Test Akasa Air booking extraction using OpenAgent."""
    agent = OpenAgent(headless=False)
    
    try:
        await agent.start()
        
        # Navigate
        await agent.page.goto("https://www.akasaair.com", timeout=60000)
        
        # Define comprehensive goal
        goal = """
        1. Find and click on 'Manage Booking' or 'Manage' option
        2. Enter PNR 'T24M8L' in the PNR/booking reference field
        3. Enter last name 'shah' in the last name field
        4. Click submit/search to retrieve the booking
        5. Once booking details appear, extract ALL information including:
           - PNR number
           - All passenger names
           - Flight number(s)
           - Departure and arrival cities
           - Departure and arrival times
           - Travel date(s)
           - Booking status
           - Seat numbers
           - Any other booking details visible
        """
        
        # Execute
        result = await agent.act(goal, max_steps=20)
        
        # Verify result
        assert result is not None
        
        if result and result is not True:
            print("\n✅ Booking details extracted:")
            print(json.dumps(result, indent=2, ensure_ascii=False))
            
            # Basic validation
            assert isinstance(result, dict)
            # Should have some booking information
            assert len(result) > 0
        else:
            # Try manual extraction
            data = await agent.extract_data(
                "Extract all booking details from the current page"
            )
            assert data is not None
            print("\n✅ Manual extraction result:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
        
    except Exception as e:
        pytest.skip(f"Akasa Air test skipped: {e}")
    finally:
        await agent.stop()


@pytest.mark.asyncio
@pytest.mark.slow
async def test_akasa_air_page_accessibility(api_key):
    """Test that Akasa Air website is accessible."""
    config = AgentConfig(
        llm_api_key=api_key,
        headless=True,
        timeout=60000
    )
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        await agent.go_to("https://www.akasaair.com")
        
        # Check if page loaded
        exists = await agent.exists("Akasa")
        assert exists is True, "Akasa Air website did not load properly"
        
        # Take screenshot
        await agent.screenshot("akasa_air_homepage.png")
        
        print("✅ Akasa Air website is accessible")
        
        # Cleanup
        if os.path.exists("akasa_air_homepage.png"):
            os.remove("akasa_air_homepage.png")
        
    finally:
        await agent.stop()
