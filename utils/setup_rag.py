"""
Setup script for RAG system.
Downloads documents and builds vector store.
"""
import sys
from pathlib import Path

# Ensure project root is on the path regardless of where the script is run from
sys.path.insert(0, str(Path(__file__).parent.parent))

def main():
    print("=" * 60)
    print("RAG System Setup")
    print("=" * 60)
    print()
    
    # Step 1: Download documents
    print("Step 1: Downloading financial documents...")
    print("-" * 60)
    try:
        from scripts.download_documents import download_documents
        download_documents()
    except Exception as e:
        print(f"✗ Error downloading documents: {e}")
        return 1
    
    print()
    
    # Step 2: Build vector store
    print("Step 2: Building vector store...")
    print("-" * 60)
    try:
        from agent.rag.retriever import DocumentRetriever
        retriever = DocumentRetriever.build_from_documents()
    except Exception as e:
        print(f"✗ Error building vector store: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    print()
    
    # Step 3: Test retrieval
    print("Step 3: Testing retrieval...")
    print("-" * 60)
    try:
        test_query = "What is Amazon's AI business?"
        print(f"Query: {test_query}")
        results = retriever.search(test_query, k=2)
        print(f"✓ Found {len(results)} relevant documents")
        
        if results:
            print("\nSample result:")
            print("-" * 60)
            doc = results[0]
            source = doc.metadata.get("source_file", "Unknown")
            page = doc.metadata.get("page", "?")
            content = doc.page_content[:200] + "..."
            print(f"Source: {source}, Page {page}")
            print(f"Content: {content}")
    except Exception as e:
        print(f"✗ Error testing retrieval: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    print()
    print("=" * 60)
    print("✅ RAG System Setup Complete!")
    print("=" * 60)
    print()
    print("Next steps:")
    print("1. Test the agent with RAG: python tests/test_rag.py")
    print("2. Start the API: uvicorn api.main:app --reload")
    print()
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
