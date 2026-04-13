"""Agent configuration."""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field

class AgentConfig(BaseSettings):
    """Configuration for the LangGraph agent."""
    
    # AWS Bedrock
    bedrock_model_id: str = Field(
        default="anthropic.claude-3-5-sonnet-20241022-v2:0",
        alias="BEDROCK_MODEL_ID"
    )
    bedrock_region: str = Field(default="us-east-1", alias="BEDROCK_REGION")
    
    # Agent settings
    max_iterations: int = Field(default=10, alias="AGENT_MAX_ITERATIONS")
    temperature: float = Field(default=0.7, alias="AGENT_TEMPERATURE")
    
    # Langfuse
    langfuse_public_key: Optional[str] = Field(default=None, alias="LANGFUSE_PUBLIC_KEY")
    langfuse_secret_key: Optional[str] = Field(default=None, alias="LANGFUSE_SECRET_KEY")
    langfuse_host: str = Field(default="https://cloud.langfuse.com", alias="LANGFUSE_HOST")
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields from .env

# Global config instance
config = AgentConfig()
