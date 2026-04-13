"""LLM configuration with Amazon Bedrock."""
from langchain_aws import ChatBedrock
from .config import config
import logging

logger = logging.getLogger(__name__)

def get_llm(temperature: float = None, streaming: bool = True):
    """
    Get configured LLM instance (Amazon Bedrock Claude).
    
    Args:
        temperature: Override default temperature
        streaming: Enable streaming responses
        
    Returns:
        ChatBedrock instance
    """
    temp = temperature if temperature is not None else config.temperature
    
    logger.info(f"Initializing Bedrock LLM: {config.bedrock_model_id}")
    
    # Check if model_id is an ARN (for newer models like Claude 4.6)
    is_arn = config.bedrock_model_id.startswith("arn:")
    
    llm_kwargs = {
        "model_id": config.bedrock_model_id,
        "region_name": config.bedrock_region,
        "model_kwargs": {
            "temperature": temp,
            "max_tokens": 4096,
        },
        "streaming": streaming,
    }
    
    # Add provider if using ARN
    if is_arn:
        llm_kwargs["provider"] = "anthropic"
    
    llm = ChatBedrock(**llm_kwargs)
    
    return llm
