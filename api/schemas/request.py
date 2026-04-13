"""Request schemas."""
from pydantic import BaseModel, Field
from typing import Optional

class QueryRequest(BaseModel):
    """Stock query request."""
    query: str = Field(..., description="User query about stocks", min_length=1)
    stream: bool = Field(default=True, description="Enable streaming response")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "What is the stock price for Amazon right now?",
                "stream": True
            }
        }

class AuthRequest(BaseModel):
    """Authentication request."""
    username: str = Field(..., description="Cognito username")
    password: str = Field(..., description="User password")
