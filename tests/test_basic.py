"""Quick test script to verify basic setup."""
import sys
import subprocess

def test_imports():
    """Test that basic imports work."""
    print("Testing imports...")
    try:
        import fastapi
        print(f"✓ FastAPI {fastapi.__version__}")
        
        import pydantic
        print(f"✓ Pydantic {pydantic.__version__}")
        
        import uvicorn
        print(f"✓ Uvicorn installed")
        
        print("\n✓ All basic imports successful!")
        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False

def test_api_structure():
    """Test that API files are properly structured."""
    print("\nTesting API structure...")
    try:
        from api.main import app
        print(f"✓ FastAPI app loaded: {app.title}")
        
        from api.schemas.request import QueryRequest
        print("✓ Request schemas loaded")
        
        from api.schemas.response import QueryResponse
        print("✓ Response schemas loaded")
        
        print("\n✓ API structure is valid!")
        return True
    except Exception as e:
        print(f"✗ Structure error: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("Stock Agent AWS - Basic Setup Test")
    print("=" * 50 + "\n")
    
    success = True
    success = test_imports() and success
    success = test_api_structure() and success
    
    if success:
        print("\n" + "=" * 50)
        print("✓ ALL TESTS PASSED!")
        print("=" * 50)
        print("\nNext step: Run the API server")
        print("Command: python -m uvicorn api.main:app --reload")
    else:
        print("\n" + "=" * 50)
        print("✗ SOME TESTS FAILED")
        print("=" * 50)
        sys.exit(1)
