"""Example: Generate automated test from user actions."""

import asyncio
from smartagent import SmartAgent


async def main():
    """Record actions and generate test."""
    agent = SmartAgent()
    
    try:
        await agent.start()
        
        # Navigate and perform actions
        await agent.go_to("https://example.com")
        await agent.act("Click the login button")
        await agent.act("Type 'testuser@example.com' in the email field")
        await agent.act("Type 'password123' in the password field")
        await agent.act("Click the submit button")
        
        # Verify login
        if await agent.exists("Dashboard"):
            print("✓ Login successful")
        
        # Generate test from recorded actions
        test_code = await agent.generate_test("test_login_flow.py")
        
        print("\nGenerated Test Code:")
        print("=" * 60)
        print(test_code)
        print("=" * 60)
        print("\nTest saved to: test_login_flow.py")
        
    finally:
        await agent.stop()


if __name__ == "__main__":
    asyncio.run(main())
