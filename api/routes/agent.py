"""Agent query endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from api.schemas.request import QueryRequest
from api.schemas.response import QueryResponse, AgentEvent
from agent.observability import trace_agent_execution, get_trace_url, is_langfuse_enabled
from auth import get_current_user
from datetime import datetime
import json
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agent", tags=["agent"])

@router.post("/query", response_model=QueryResponse)
async def query_agent(request: QueryRequest, user: dict = Depends(get_current_user)):
    """
    Query the stock agent (non-streaming).
    
    Args:
        request: Query request with user question
        
    Returns:
        Complete agent response
    """
    try:
        start_time = datetime.utcnow()
        
        logger.info(f"Processing query: {request.query}")
        
        # Run agent without streaming
        final_result = None
        async for result in trace_agent_execution(request.query, stream=False):
            final_result = result
        
        if not final_result:
            raise HTTPException(status_code=500, detail="Agent returned no result")
        
        # Extract answer from messages
        messages = final_result.get("messages", [])
        answer = ""
        
        for msg in reversed(messages):
            if hasattr(msg, "content") and msg.content:
                answer = msg.content
                break
        
        # Calculate execution time
        execution_time = (datetime.utcnow() - start_time).total_seconds()
        
        # Get trace URL if Langfuse is enabled
        trace_id = get_trace_url() if is_langfuse_enabled() else None
        
        return QueryResponse(
            query=request.query,
            answer=answer,
            trace_id=trace_id,
            execution_time=execution_time
        )
        
    except Exception as e:
        logger.error(f"Error processing query: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/query/stream")
async def query_agent_stream(request: QueryRequest, user: dict = Depends(get_current_user)):
    """
    Query the stock agent with streaming response.
    
    Args:
        request: Query request with user question
        
    Returns:
        Server-Sent Events stream with agent events
    """
    async def event_generator():
        """Generate SSE events from agent stream."""
        try:
            logger.info(f"Processing streaming query: {request.query}")
            
            async for event in trace_agent_execution(request.query, stream=True):
                # Extract messages from event
                messages = event.get("messages", [])
                
                if not messages:
                    continue
                
                last_message = messages[-1]
                
                # Determine event type
                event_type = "unknown"
                content = ""
                metadata = {}
                
                if hasattr(last_message, "content"):
                    content = last_message.content
                    
                    # Check if it's a tool call
                    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
                        event_type = "tool_call"
                        metadata["tools"] = [
                            {
                                "name": tc.get("name"),
                                "args": tc.get("args")
                            }
                            for tc in last_message.tool_calls
                        ]
                    elif hasattr(last_message, "type") and last_message.type == "tool":
                        event_type = "tool_result"
                    else:
                        event_type = "answer"
                
                # Create event
                agent_event = AgentEvent(
                    event_type=event_type,
                    content=content,
                    metadata=metadata,
                    timestamp=datetime.utcnow()
                )
                
                # Send as SSE
                yield f"data: {agent_event.model_dump_json()}\n\n"
            
            # Send completion event
            completion_event = AgentEvent(
                event_type="complete",
                content="Query completed",
                metadata={"trace_url": get_trace_url()} if is_langfuse_enabled() else {},
                timestamp=datetime.utcnow()
            )
            yield f"data: {completion_event.model_dump_json()}\n\n"
            
        except Exception as e:
            logger.error(f"Error in streaming query: {e}", exc_info=True)
            error_event = AgentEvent(
                event_type="error",
                content=str(e),
                timestamp=datetime.utcnow()
            )
            yield f"data: {error_event.model_dump_json()}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )
