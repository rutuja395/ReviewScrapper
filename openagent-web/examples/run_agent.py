import asyncio
import os
import sys
import argparse
import json
from dotenv import load_dotenv

# Add src to path so we can import openagent
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from openagent.agent import OpenAgent

async def main():
    # Load environment variables
    load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
    
    # Check for API Key
    if not os.environ.get("OPENAI_API_KEY"):
        print("Please set OPENAI_API_KEY environment variable in openagent-web/.env")
        return

    # Parse Arguments
    parser = argparse.ArgumentParser(description="Universal Web Agent")
    parser.add_argument("url", help="The starting URL")
    parser.add_argument("goal", help="The goal for the agent to achieve")
    parser.add_argument("--headless", action="store_true", help="Run in headless mode")
    parser.add_argument("--max-steps", type=int, default=15, help="Maximum steps to take")
    args = parser.parse_args()

    # Initialize the agent
    print(f"🚀 Initializing agent...")
    print(f"🌐 URL: {args.url}")
    print(f"🎯 Goal: {args.goal}")
    
    agent = OpenAgent(headless=args.headless)
    
    try:
        await agent.start()
        
        # Navigate
        await agent.page.goto(args.url)
        
        # Run the agent loop
        result = await agent.act(args.goal, max_steps=args.max_steps)
        
        if result:
            print("\n✨ Mission Accomplished!")
            if result is not True:
                print("\n📦 Extracted Data:")
                print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print("\n💀 Mission Failed (or timed out).")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        await agent.stop()

if __name__ == "__main__":
    asyncio.run(main())
