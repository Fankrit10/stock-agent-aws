"""Test the LangGraph agent."""
import asyncio
import sys
from agent.graph import run_agent
from agent.config import config
from agent.observability import is_langfuse_enabled, get_trace_url
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_agent_simple():
    """Test agent with a simple query."""
    print("\n" + "="*50)
    print("Test 1: Simple Real-Time Price Query")
    print("="*50)
    
    query = "What is the stock price for Amazon right now?"
    print(f"\nQuery: {query}\n")
    
    try:
        async for event in run_agent(query, stream=False):
            messages = event.get("messages", [])
            
            print(f"\nIteration {event.get('iterations', 0)}:")
            print(f"Total messages: {len(messages)}")
            
            # Print last message
            if messages:
                last_msg = messages[-1]
                print(f"Last message type: {type(last_msg).__name__}")
                
                if hasattr(last_msg, "content"):
                    print(f"Content: {last_msg.content[:200]}...")
                
                if hasattr(last_msg, "tool_calls") and last_msg.tool_calls:
                    print(f"Tool calls: {len(last_msg.tool_calls)}")
                    for tc in last_msg.tool_calls:
                        print(f"  - {tc.get('name')}: {tc.get('args')}")
        
        if is_langfuse_enabled():
            trace_url = get_trace_url()
            print(f"\nLangfuse trace: {trace_url}")
        
        print("\n✓ Test 1 passed!")
        return True
        
    except Exception as e:
        print(f"\n✗ Test 1 failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_agent_streaming():
    """Test agent with streaming."""
    print("\n" + "="*50)
    print("Test 2: Streaming Response")
    print("="*50)
    
    query = "What is the current price of AMZN?"
    print(f"\nQuery: {query}\n")
    
    try:
        event_count = 0
        async for event in run_agent(query, stream=True):
            event_count += 1
            messages = event.get("messages", [])
            
            if messages:
                last_msg = messages[-1]
                if hasattr(last_msg, "content") and last_msg.content:
                    print(f"Event {event_count}: {last_msg.content[:100]}...")
        
        print(f"\n✓ Test 2 passed! ({event_count} events)")
        return True
        
    except Exception as e:
        print(f"\n✗ Test 2 failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_configuration():
    """Test configuration."""
    print("\n" + "="*50)
    print("Configuration Test")
    print("="*50)
    
    print(f"\nBedrock Model: {config.bedrock_model_id}")
    print(f"Bedrock Region: {config.bedrock_region}")
    print(f"Max Iterations: {config.max_iterations}")
    print(f"Temperature: {config.temperature}")
    print(f"Langfuse Enabled: {is_langfuse_enabled()}")
    
    if is_langfuse_enabled():
        print(f"Langfuse Host: {config.langfuse_host}")
        print("✓ Langfuse configured")
    else:
        print("⚠ Langfuse not configured (observability disabled)")
    
    return True

async def main():
    """Run all tests."""
    print("="*50)
    print("Stock Agent - Test Suite")
    print("="*50)
    
    # Test configuration
    await test_configuration()
    
    # Test simple query
    test1 = await test_agent_simple()
    
    # Test streaming
    test2 = await test_agent_streaming()
    
    # Summary
    print("\n" + "="*50)
    print("Test Summary")
    print("="*50)
    print(f"Configuration: ✓")
    print(f"Simple Query: {'✓' if test1 else '✗'}")
    print(f"Streaming: {'✓' if test2 else '✗'}")
    
    if test1 and test2:
        print("\n✓ ALL TESTS PASSED!")
        return 0
    else:
        print("\n✗ SOME TESTS FAILED")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
