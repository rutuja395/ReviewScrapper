"""Simple demo - Test the SmartAgent framework."""

import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from smartagent import SmartAgent
from dotenv import load_dotenv

# Load environment variables
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '..', '..', '.env'))


async def main():
    """Simple demonstration of SmartAgent capabilities."""
    
    print("🚀 SmartAgent Demo Starting...")
    print("=" * 60)
    
    agent = SmartAgent()
    
    try:
        print("\n1. Starting browser...")
        await agent.start()
        print("   ✓ Browser started")
        
        print("\n2. Navigating to example.com...")
        await agent.go_to("https://google.com")
        print("   ✓ Navigation complete")
        
        print("\n3. Taking screenshot...")
        await agent.screenshot("example_page.png")
        print("   ✓ Screenshot saved to: example_page.png")
        
        print("\n4. Checking if 'Example Domain' exists...")
        if await agent.exists("Example Domain"):
            print("   ✓ Text found on page")
        else:
            print("   ✗ Text not found")
        
        print("\n5. Getting page title...")
        title = await agent.page.title()
        print(f"   ✓ Page title: {title}")
        
        print("\n" + "=" * 60)
        print("✅ Demo completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        print("\n6. Cleaning up...")
        await agent.stop()
        print("   ✓ Browser closed")


if __name__ == "__main__":
    asyncio.run(main())
