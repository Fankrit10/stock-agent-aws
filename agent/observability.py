"""Langfuse v4 observability integration."""
import logging
from typing import Optional
from .config import config

logger = logging.getLogger(__name__)

_langfuse_client = None
_last_trace_url: Optional[str] = None


def get_langfuse_client():
    global _langfuse_client

    if _langfuse_client is not None:
        return _langfuse_client

    if not config.langfuse_public_key or not config.langfuse_secret_key:
        logger.warning("Langfuse not configured — observability disabled.")
        return None

    try:
        from langfuse import Langfuse
        _langfuse_client = Langfuse(
            public_key=config.langfuse_public_key,
            secret_key=config.langfuse_secret_key,
            host=config.langfuse_host,
        )
        _langfuse_client.auth_check()
        logger.info("Langfuse client initialized (v4)")
        return _langfuse_client
    except Exception as e:
        logger.error(f"Failed to initialize Langfuse: {e}")
        return None


def is_langfuse_enabled() -> bool:
    return get_langfuse_client() is not None


async def trace_agent_execution(query: str, stream: bool = True):
    """Run agent wrapped in a Langfuse v4 observation. Yields agent events."""
    global _last_trace_url

    from .graph import run_agent

    client = get_langfuse_client()

    if not client:
        async for event in run_agent(query, stream=stream):
            yield event
        return

    try:
        with client.start_as_current_observation(
            name="stock_agent_query",
            metadata={"query": query, "stream": stream, "model": config.bedrock_model_id},
        ):
            async for event in run_agent(query, stream=stream):
                yield event

            try:
                _last_trace_url = client.get_trace_url()
                logger.info(f"Langfuse trace: {_last_trace_url}")
            except Exception as e:
                logger.warning(f"Could not get trace URL: {e}")
                _last_trace_url = None

    except Exception as e:
        logger.error(f"Langfuse tracing error: {e} — running without tracing")
        async for event in run_agent(query, stream=stream):
            yield event
    finally:
        try:
            client.flush()
        except Exception:
            pass


def get_trace_url() -> Optional[str]:
    return _last_trace_url


# Initialize on module load
get_langfuse_client()
