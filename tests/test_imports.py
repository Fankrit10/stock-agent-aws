"""Test that all imports work correctly."""
import sys

def test_imports():
    """Test all module imports."""
    print("="*50)
    print("Testing Imports")
    print("="*50)
    
    try:
        print("\n1. Testing agent.config...")
        from agent.config import config
        print(f"   ✓ Config loaded")
        print(f"   - Bedrock Model: {config.bedrock_model_id}")
        print(f"   - Max Iterations: {config.max_iterations}")
        
        print("\n2. Testing agent.llm...")
        from agent.llm import get_llm
        print(f"   ✓ LLM module loaded")
        
        print("\n3. Testing agent.tools...")
        from agent.tools.langchain_tools import LANGCHAIN_TOOLS
        print(f"   ✓ Tools loaded: {len(LANGCHAIN_TOOLS)} tools")
        for tool in LANGCHAIN_TOOLS:
            print(f"     - {tool.name}")
        
        print("\n4. Testing agent.graph...")
        from agent.graph import agent_graph
        print(f"   ✓ Agent graph created")
        
        print("\n5. Testing agent.observability...")
        from agent.observability import is_langfuse_enabled, get_langfuse_client
        langfuse_enabled = is_langfuse_enabled()
        print(f"   ✓ Observability module loaded")
        print(f"   - Langfuse enabled: {langfuse_enabled}")
        
        print("\n6. Testing API...")
        from api.main import app
        print(f"   ✓ FastAPI app loaded: {app.title}")
        
        print("\n7. Testing API routes...")
        from api.routes.agent import router
        print(f"   ✓ Agent router loaded")
        print(f"   - Routes: {len(router.routes)}")
        
        print("\n" + "="*50)
        print("✓ ALL IMPORTS SUCCESSFUL!")
        print("="*50)
        
        print("\n📋 Summary:")
        print(f"  - Agent configured: ✓")
        print(f"  - Tools available: {len(LANGCHAIN_TOOLS)}")
        print(f"  - Langfuse: {'✓ Enabled' if langfuse_enabled else '⚠ Disabled'}")
        print(f"  - API ready: ✓")
        
        print("\n🎯 Next Steps:")
        if not langfuse_enabled:
            print("  ⚠ Langfuse not configured (observability disabled)")
            print("    Add LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY to .env")
        
        print("\n  To test with Bedrock:")
        print("    1. Request Bedrock access in AWS Console")
        print("    2. Run: python test_agent.py")
        print("\n  To start API:")
        print("    python -m uvicorn api.main:app --reload")
        
        return True
        
    except Exception as e:
        print(f"\n✗ Import failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_imports()
    sys.exit(0 if success else 1)
