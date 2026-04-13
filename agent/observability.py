"""Langfuse observability integration."""
from langfuse import Langfuse
from .config import config
import logging
from typing import Optional
from functools import wraps
import asyncio

logger = logging.getLogger(__name__)

# Initialize Langfuse client
_langfuse_client: Optional[Langfuse] = None

def get_langfuse_client() -> Optional[Langfuse]:
    """
    Get or create Langfuse client.
    
    Returns:
        Langfuse client or None if not configured
    """
    global _langfuse_client
    
    if _langfuse_client is not None:
        return _langfuse_client
    
    # Check if Langfuse is configured
    if not config.langfuse_public_key or not config.langfuse_secret_key:
        logger.warning("Langfuse not configured. Observability disabled.")
        return None
    
    try:
        _langfuse_client = Langfuse(
            public_key=config.langfuse_public_key,
            secret_key=config.langfuse_secret_key,
            host=config.langfuse_host,
        )
        logger.info("Langfuse client initialized successfully")
        return _langfuse_client
    except Exception as e:
        logger.error(f"Failed to initialize Langfuse: {e}")
        return None

def is_langfuse_enabled() -> bool:
    """Check if Langfuse is enabled and configured."""
    return get_langfuse_client() is not None

# Current trace ID (thread-local would be better in production)
_current_trace_id: Optional[str] = None

async def trace_agent_execution(query: str, stream: bool = True):
    """
    Trace agent execution with Langfuse.
    
    Args:
        query: User query
        stream: Enable streaming
        
    Returns:
        Agent response
    """
    global _current_trace_id
    
    from .graph import run_agent
    
    client = get_langfuse_client()
    trace = None
    
    # Create trace if Langfuse is enabled
    if client:
        try:
            trace = client.trace(
                name="stock_agent_query",
                user_id="api_user",
                metadata={
                    "query": query,
                    "stream": stream,
                    "model": config.bedrock_model_id,
                }
            )
            _current_trace_id = trace.id
            logger.info(f"Created Langfuse trace: {trace.id}")
        except Exception as e:
            logger.error(f"Failed to create Langfuse trace: {e}")
    
    try:
        # Run agent
        async for event in run_agent(query, stream=stream):
            yield event
    finally:
        # Flush trace
        if client and trace:
            try:
                client.flush()
            except Exception as e:
                logger.error(f"Failed to flush Langfuse: {e}")

def get_trace_url() -> Optional[str]:
    """
    Get the URL of the current trace.
    
    Returns:
        Trace URL or None
    """
    global _current_trace_id
    
    if _current_trace_id and is_langfuse_enabled():
        return f"{config.langfuse_host}/trace/{_current_trace_id}"
    return None

# Initialize client on module load
get_langfuse_client()
