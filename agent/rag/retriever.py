"""
Vector store and retriever using FAISS.
"""
import time
from pathlib import Path
from typing import List
from langchain_community.vectorstores import FAISS
from langchain.schema import Document
from .embeddings import get_embeddings
from .document_processor import DocumentProcessor

EMBED_BATCH_SIZE = 50  # chunks per Bedrock call batch

class DocumentRetriever:
    """Retriever for financial documents using FAISS."""

    def __init__(self, vector_store_path: str = "data/vector_store"):
        self.vector_store_path = Path(vector_store_path)
        self.embeddings = get_embeddings()
        self.vector_store = None
        self.retriever = None

    def create_vector_store(self, documents: List[Document]):
        """Create FAISS vector store from documents, in batches with progress logging."""
        total = len(documents)
        print(f"[embeddings] Creating embeddings for {total} chunks (batch size={EMBED_BATCH_SIZE})...")
        print(f"   This can take several minutes for large document sets — hang tight.")

        start = time.time()
        self.vector_store = None

        for batch_start in range(0, total, EMBED_BATCH_SIZE):
            batch_end = min(batch_start + EMBED_BATCH_SIZE, total)
            batch = documents[batch_start:batch_end]
            batch_num = batch_start // EMBED_BATCH_SIZE + 1
            total_batches = (total + EMBED_BATCH_SIZE - 1) // EMBED_BATCH_SIZE

            print(f"   [{batch_num}/{total_batches}] Embedding chunks {batch_start+1}–{batch_end} ...", flush=True)
            batch_t0 = time.time()

            if self.vector_store is None:
                self.vector_store = FAISS.from_documents(batch, self.embeddings)
            else:
                self.vector_store.add_documents(batch)

            elapsed_batch = time.time() - batch_t0
            elapsed_total = time.time() - start
            batches_done = batch_num
            batches_left = total_batches - batches_done
            eta = (elapsed_total / batches_done) * batches_left if batches_done else 0
            print(f"   └─ batch done in {elapsed_batch:.1f}s  |  total {elapsed_total:.0f}s elapsed  |  ~{eta:.0f}s remaining")

        print(f"[OK] Vector store created -- {total} chunks embedded in {time.time()-start:.1f}s")
    
    def save_vector_store(self):
        """Save vector store to disk."""
        if self.vector_store is None:
            raise ValueError("No vector store to save. Create one first.")
        
        self.vector_store_path.mkdir(parents=True, exist_ok=True)
        self.vector_store.save_local(str(self.vector_store_path))
        print(f"[saved] Vector store saved to: {self.vector_store_path.absolute()}")
    
    def load_vector_store(self):
        """Load vector store from disk."""
        if not self.vector_store_path.exists():
            raise FileNotFoundError(f"Vector store not found: {self.vector_store_path}")
        
        self.vector_store = FAISS.load_local(
            str(self.vector_store_path),
            self.embeddings,
            allow_dangerous_deserialization=True
        )
        print(f"[loaded] Vector store loaded from: {self.vector_store_path.absolute()}")
    
    def get_retriever(self, k: int = 4):
        """Get retriever for similarity search."""
        if self.vector_store is None:
            try:
                self.load_vector_store()
            except FileNotFoundError:
                raise ValueError("No vector store available. Create or load one first.")
        
        self.retriever = self.vector_store.as_retriever(
            search_kwargs={"k": k}
        )
        return self.retriever
    
    def search(self, query: str, k: int = 4) -> List[Document]:
        """Search for relevant documents."""
        if self.vector_store is None:
            self.load_vector_store()
        
        results = self.vector_store.similarity_search(query, k=k)
        return results
    
    @classmethod
    def build_from_documents(cls, documents_dir: str = "data/documents", 
                            vector_store_path: str = "data/vector_store"):
        """Build complete retriever from PDF documents."""
        print("=" * 60)
        print("Building Document Retriever")
        print("=" * 60)
        
        # Process documents
        processor = DocumentProcessor()
        chunks = processor.process_documents(documents_dir)
        
        # Create retriever
        retriever = cls(vector_store_path)
        retriever.create_vector_store(chunks)
        retriever.save_vector_store()
        
        print("=" * 60)
        print("[OK] Retriever built successfully!")
        print("=" * 60)
        
        return retriever
