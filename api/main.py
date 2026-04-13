"""FastAPI application entry point."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from api.routes import agent
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Stock Agent API",
    description="AI Agent for real-time and historical stock price queries",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(agent.router)

@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Stock Agent API",
        "version": "1.0.0"
    }

@app.get("/health")
async def health():
    """Detailed health check."""
    from agent.observability import is_langfuse_enabled
    from agent.config import config
    
    return {
        "status": "healthy",
        "checks": {
            "api": "ok",
            "agent": "ok",
            "langfuse": "ok" if is_langfuse_enabled() else "disabled",
            "bedrock": config.bedrock_model_id
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
