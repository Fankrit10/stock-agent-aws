"""
Document processor for loading and chunking PDFs.

Set PAGE_LIMIT env var to cap the total pages loaded (useful for fast testing).
  PAGE_LIMIT=1   → only 1 page from the first PDF
  PAGE_LIMIT=10  → up to 10 pages total across all PDFs
  PAGE_LIMIT=0   → no limit (default, processes everything)
"""
import os
from pathlib import Path
from typing import List
from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document


def _page_limit() -> int:
    """Return PAGE_LIMIT from env, 0 means no limit."""
    try:
        return int(os.getenv("PAGE_LIMIT", "0"))
    except ValueError:
        return 0


class DocumentProcessor:
    """Process PDF documents for RAG."""

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
        )

    def load_pdf(self, filepath: str) -> List[Document]:
        """Load a single PDF file."""
        loader = PyPDFLoader(filepath)
        documents = loader.load()
        return documents

    def load_all_pdfs(self, directory: str = "data/documents") -> List[Document]:
        """Load all PDFs from directory, respecting PAGE_LIMIT."""
        pdf_dir = Path(directory)

        if not pdf_dir.exists():
            raise FileNotFoundError(f"Directory not found: {directory}")

        pdf_files = sorted(pdf_dir.glob("*.pdf"))

        if not pdf_files:
            raise FileNotFoundError(f"No PDF files found in {directory}")

        limit = _page_limit()
        if limit:
            print(f"[pdf] Loading PDFs (PAGE_LIMIT={limit} total pages)...")
        else:
            print(f"[pdf] Loading {len(pdf_files)} PDF files...")

        all_documents: List[Document] = []

        for pdf_file in pdf_files:
            if limit and len(all_documents) >= limit:
                break

            print(f"  Loading {pdf_file.name}...")
            docs = self.load_pdf(str(pdf_file))

            # Add source metadata
            for doc in docs:
                doc.metadata["source_file"] = pdf_file.name

            # Apply per-file cap so we don't overshoot PAGE_LIMIT
            if limit:
                remaining = limit - len(all_documents)
                docs = docs[:remaining]

            all_documents.extend(docs)
            print(f"    [OK] {len(docs)} pages loaded from {pdf_file.name}")

            if limit and len(all_documents) >= limit:
                print(f"  PAGE_LIMIT={limit} reached, skipping remaining files.")
                break

        print(f"[OK] Total pages loaded: {len(all_documents)}")
        return all_documents
    
    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """Split documents into chunks."""
        print(f"[split] Splitting into chunks (size={self.chunk_size}, overlap={self.chunk_overlap})...")
        chunks = self.text_splitter.split_documents(documents)
        print(f"[OK] Created {len(chunks)} chunks")
        return chunks
    
    def process_documents(self, directory: str = "data/documents") -> List[Document]:
        """Load and chunk all documents."""
        documents = self.load_all_pdfs(directory)
        chunks = self.chunk_documents(documents)
        return chunks
