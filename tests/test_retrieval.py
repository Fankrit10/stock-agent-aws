"""
Simple test for document retrieval.
"""
from agent.rag.retriever import DocumentRetriever

def test_retrieval():
    """Test basic retrieval functionality."""
    
    print("=" * 60)
    print("Document Retrieval Test")
    print("=" * 60)
    print()
    
    # Load retriever
    print("Loading retriever...")
    try:
        retriever = DocumentRetriever()
        retriever.load_vector_store()
        print("✓ Retriever loaded")
    except Exception as e:
        print(f"✗ Failed to load retriever: {e}")
        print("\nRun 'python setup_rag.py' first to build the vector store.")
        return False
    
    print()
    
    # Test queries
    test_queries = [
        "What is Amazon's AI business?",
        "office space North America",
        "AWS revenue growth",
        "Q3 2025 earnings",
    ]
    
    for i, query in enumerate(test_queries, 1):
        print(f"Test {i}: {query}")
        print("-" * 60)
        
        try:
            results = retriever.search(query, k=2)
            print(f"✓ Found {len(results)} results")
            
            if results:
                doc = results[0]
                source = doc.metadata.get("source_file", "Unknown")
                page = doc.metadata.get("page", "?")
                content = doc.page_content[:150].replace('\n', ' ')
                print(f"  Source: {source}, Page {page}")
                print(f"  Preview: {content}...")
            
        except Exception as e:
            print(f"✗ Error: {e}")
        
        print()
    
    print("=" * 60)
    print("✅ Retrieval test complete!")
    print("=" * 60)
    
    return True

if __name__ == "__main__":
    success = test_retrieval()
    exit(0 if success else 1)
