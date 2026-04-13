"""
Script to download Amazon financial documents for RAG knowledge base.
"""
import os
import requests
from pathlib import Path

# Document URLs
DOCUMENTS = {
    "amazon-2024-annual-report.pdf": "https://s2.q4cdn.com/299287126/files/doc_financials/2025/ar/Amazon-2024-Annual-Report.pdf",
    "amazon-q3-2025-earnings.pdf": "https://s2.q4cdn.com/299287126/files/doc_financials/2025/q3/AMZN-Q3-2025-Earnings-Release.pdf",
    "amazon-q2-2025-earnings.pdf": "https://s2.q4cdn.com/299287126/files/doc_financials/2025/q2/AMZN-Q2-2025-Earnings-Release.pdf",
}

def download_documents():
    """Download all financial documents."""
    # Create data directory
    data_dir = Path("data/documents")
    data_dir.mkdir(parents=True, exist_ok=True)
    
    print("📥 Downloading Amazon financial documents...")
    print("=" * 60)
    
    for filename, url in DOCUMENTS.items():
        filepath = data_dir / filename
        
        # Skip if already downloaded
        if filepath.exists():
            print(f"✓ {filename} (already exists)")
            continue
        
        try:
            print(f"⏳ Downloading {filename}...")
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            # Save file
            with open(filepath, 'wb') as f:
                f.write(response.content)
            
            size_mb = len(response.content) / (1024 * 1024)
            print(f"✓ {filename} ({size_mb:.2f} MB)")
            
        except Exception as e:
            print(f"✗ Failed to download {filename}: {e}")
    
    print("=" * 60)
    print("✅ Download complete!")
    print(f"📁 Documents saved to: {data_dir.absolute()}")

if __name__ == "__main__":
    download_documents()
