"""Pytest configuration and fixtures."""

import pytest
import asyncio
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def api_key():
    """Get API key from environment."""
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        pytest.skip("OPENAI_API_KEY not set")
    return key


@pytest.fixture
def test_url():
    """Simple test page URL."""
    return "https://example.com"


@pytest.fixture
def httpbin_url():
    """HTTPBin test URL for forms."""
    return "https://httpbin.org/forms/post"
