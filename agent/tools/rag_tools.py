"""
RAG tools for searching financial documents.
"""
from langchain.tools import tool
from ..rag.retriever import DocumentRetriever

# Global retriever instance
_retriever = None

def get_retriever():
    """Get or create retriever instance."""
    global _retriever
    if _retriever is None:
        _retriever = DocumentRetriever()
        _retriever.load_vector_store()
    return _retriever

@tool
def search_financial_documents(query: str) -> str:
    """
    Search Amazon financial documents for relevant information.
    
    Use this tool to find information from:
    - Amazon 2024 Annual Report
    - Amazon Q3 2025 Earnings Release
    - Amazon Q2 2025 Earnings Release
    
    Args:
        query: The search query about Amazon's financials, business, or operations
        
    Returns:
        Relevant excerpts from financial documents
    """
    try:
        retriever = get_retriever()
        results = retriever.search(query, k=3)
        
        if not results:
            return "No relevant information found in financial documents."
        
        # Format results
        context_parts = []
        for i, doc in enumerate(results, 1):
            source = doc.metadata.get("source_file", "Unknown")
            page = doc.metadata.get("page", "?")
            content = doc.page_content.strip()
            
            context_parts.append(
                f"[Source {i}: {source}, Page {page}]\n{content}"
            )
        
        return "\n\n---\n\n".join(context_parts)
        
    except Exception as e:
        return f"Error searching documents: {str(e)}"
