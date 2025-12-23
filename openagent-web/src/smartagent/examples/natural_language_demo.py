"""Example: Natural language browser automation."""

import asyncio
from smartagent import SmartAgent, AgentConfig


async def main():
    """Demonstrate natural language commands."""
    
    # Custom configuration
    config = AgentConfig(
        headless=False,  # Show browser
        stealth_mode=True,
        llm_model="gpt-4o-mini"
    )
    
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        
        # Navigate
        print("→ Going to website...")
        await agent.go_to("https://www.google.com")
        
        # Natural language actions
        print("→ Typing search query...")
        await agent.act("Type 'Python web scraping' in the search box")
        
        print("→ Clicking search...")
        await agent.act("Click the Google Search button")
        
        # Wait for results
        await asyncio.sleep(2)
        
        print("→ Checking results...")
        if await agent.exists("results"):
            print("✓ Search completed successfully")
        
        # Take screenshot
        await agent.screenshot("search_results.png")
        print("✓ Screenshot saved")
        
    finally:
        await agent.stop()


if __name__ == "__main__":
    asyncio.run(main())
