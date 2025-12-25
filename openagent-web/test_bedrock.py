#!/usr/bin/env python3
"""
Test script for Bedrock integration
"""

import os
import sys
import asyncio
from dotenv import load_dotenv

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

load_dotenv()

async def test_bedrock_integration():
    """Test basic Bedrock functionality"""
    print("🧪 Testing Bedrock Integration...")
    
    # Check environment variables
    required_vars = ['AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', 'AWS_REGION', 'BEDROCK_MODEL']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"❌ Missing environment variables: {missing_vars}")
        print("Please set these in your .env file:")
        for var in missing_vars:
            print(f"  {var}=<your_value>")
        return False
    
    print("✅ Environment variables configured")
    
    try:
        # Test SmartAgent with Bedrock
        from smartagent import SmartAgent
        
        agent = SmartAgent()
        print("✅ SmartAgent initialized with Bedrock")
        
        # Test basic functionality (without browser)
        print("🔍 Testing Bedrock LLM directly...")
        
        # This will test the LLM initialization
        await agent.start()
        print("✅ Agent started successfully")
        
        await agent.stop()
        print("✅ Agent stopped successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_openagent_bedrock():
    """Test OpenAgent with Bedrock"""
    print("\n🧪 Testing OpenAgent with Bedrock...")
    
    try:
        from openagent.agent import OpenAgent
        
        agent = OpenAgent(headless=True)
        print("✅ OpenAgent initialized with Bedrock")
        
        # Test Bedrock invocation directly
        response = agent._invoke_bedrock(
            "You are a helpful assistant.",
            "Say 'Hello from Bedrock!' in JSON format: {\"message\": \"your response\"}"
        )
        
        print(f"✅ Bedrock response: {response[:100]}...")
        return True
        
    except Exception as e:
        print(f"❌ OpenAgent test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests"""
    print("🚀 Starting Bedrock Integration Tests\n")
    
    # Test environment
    print("📋 Environment Check:")
    print(f"  AWS_ACCESS_KEY_ID: {'✅ Set' if os.getenv('AWS_ACCESS_KEY_ID') else '❌ Missing'}")
    print(f"  AWS_SECRET_ACCESS_KEY: {'✅ Set' if os.getenv('AWS_SECRET_ACCESS_KEY') else '❌ Missing'}")
    print(f"  AWS_REGION: {os.getenv('AWS_REGION', '❌ Missing')}")
    print(f"  BEDROCK_MODEL: {os.getenv('BEDROCK_MODEL', '❌ Missing')}")
    
    # Run async tests
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        # Test SmartAgent
        success1 = loop.run_until_complete(test_bedrock_integration())
        
        # Test OpenAgent
        success2 = loop.run_until_complete(test_openagent_bedrock())
        
        if success1 and success2:
            print("\n🎉 All tests passed! Bedrock integration is working.")
        else:
            print("\n❌ Some tests failed. Check the output above.")
            
    finally:
        loop.close()

if __name__ == "__main__":
    main()