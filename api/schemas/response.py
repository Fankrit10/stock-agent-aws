"""Response schemas."""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime

class TokenResponse(BaseModel):
    """Authentication token response."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class AgentEvent(BaseModel):
    """Single agent event in stream."""
    event_type: str = Field(..., description="Type of event: thought, action, observation, answer")
    content: str = Field(..., description="Event content")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Additional metadata")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class QueryResponse(BaseModel):
    """Complete query response (non-streaming)."""
    query: str
    answer: str
    sources: Optional[List[str]] = None
    trace_id: Optional[str] = Field(default=None, description="Langfuse trace ID")
    execution_time: Optional[float] = None
