"""FastAPI application entry point."""
import os
import logging
import boto3
from botocore.exceptions import ClientError
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import agent
from api.routes import auth as auth_routes
from api.pages import router as pages_router
from api.gradio_app import build_gradio_app
import gradio as gr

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
app.include_router(auth_routes.router)
app.include_router(agent.router)
app.include_router(pages_router)

# ---------------------------------------------------------------------------
# Gradio auth — delegates to Cognito so any user pool member can log in.
# Falls back to no auth when Cognito is not configured (local dev).
# ---------------------------------------------------------------------------
_COGNITO_CLIENT_ID = os.getenv("COGNITO_CLIENT_ID", "")
_COGNITO_REGION = os.getenv("COGNITO_REGION", os.getenv("AWS_REGION", "us-east-1"))


def _cognito_auth(username: str, password: str) -> bool:
    """Validate Gradio login credentials against Cognito USER_PASSWORD_AUTH."""
    if not _COGNITO_CLIENT_ID:
        return False
    try:
        client = boto3.client("cognito-idp", region_name=_COGNITO_REGION)
        client.initiate_auth(
            ClientId=_COGNITO_CLIENT_ID,
            AuthFlow="USER_PASSWORD_AUTH",
            AuthParameters={"USERNAME": username, "PASSWORD": password},
        )
        return True
    except ClientError as e:
        error_code = e.response["Error"]["Code"]
        if error_code not in ("NotAuthorizedException", "UserNotFoundException"):
            logger.warning("Cognito auth error: %s", e)
        return False


_gradio_auth = _cognito_auth if _COGNITO_CLIENT_ID else None

# Mount Gradio UI at /ui
gradio_demo = build_gradio_app()
app = gr.mount_gradio_app(
    app,
    gradio_demo,
    path="/ui",
    auth=_gradio_auth,
    auth_message="Stock Agent Demo — enter your Cognito credentials to continue",
)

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
