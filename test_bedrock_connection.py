"""Test Bedrock connection with a simple query."""
import asyncio
from agent.llm import get_llm
from agent.config import config
from langchain_core.messages import HumanMessage

async def test_bedrock():
    """Test basic Bedrock connection."""
    print("="*60)
    print("Testing Bedrock Connection")
    print("="*60)
    
    print(f"\nModel ID: {config.bedrock_model_id}")
    print(f"Region: {config.bedrock_region}")
    
    try:
        print("\nInitializing LLM...")
        llm = get_llm(streaming=False)
        
        print("Sending test message to Bedrock...")
        message = HumanMessage(content="Say 'Hello, I am working!' in one sentence.")
        
        response = llm.invoke([message])
        
        print("\n✓ SUCCESS!")
        print(f"\nResponse from Claude:")
        print(f"  {response.content}")
        
        return True
        
    except Exception as e:
        print(f"\n✗ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_bedrock())
    
    if success:
        print("\n" + "="*60)
        print("✓ Bedrock is working correctly!")
        print("="*60)
        print("\nYou can now run the full agent test:")
        print("  python test_agent.py")
    else:
        print("\n" + "="*60)
        print("✗ Bedrock connection failed")
        print("="*60)
        print("\nCheck:")
        print("  1. Model ID is correct")
        print("  2. Model access is granted")
        print("  3. AWS credentials are valid")
