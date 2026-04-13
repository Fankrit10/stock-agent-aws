"""
Embeddings using Amazon Bedrock Titan Embeddings.
"""
import os
from langchain_aws import BedrockEmbeddings

def get_embeddings():
    """Get Bedrock embeddings model."""
    region = os.getenv("BEDROCK_REGION", "us-east-1")
    
    # Use Titan Embeddings V2
    embeddings = BedrockEmbeddings(
        model_id="amazon.titan-embed-text-v2:0",
        region_name=region
    )
    
    return embeddings
