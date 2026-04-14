"""Cognito authentication endpoint — visible in /docs."""
import os
import logging
import boto3
from botocore.exceptions import ClientError
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])

_COGNITO_CLIENT_ID = os.getenv("COGNITO_CLIENT_ID", "")
_COGNITO_REGION = os.getenv("COGNITO_REGION", os.getenv("AWS_REGION", "us-east-1"))


class LoginRequest(BaseModel):
    username: str
    password: str

    class Config:
        json_schema_extra = {
            "example": {"username": "Usertest123", "password": "Usertest123"}
        }


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "Bearer"
    expires_in: int


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="Login — get a JWT token",
    description=(
        "Authenticate with Cognito USER_PASSWORD_AUTH flow. "
        "Use the returned `access_token` as `Authorization: Bearer <token>` "
        "on the `/agent/query` endpoints.\n\n"
        "**Demo credentials:** `Usertest123` / `Usertest123`"
    ),
)
async def login(request: LoginRequest):
    if not _COGNITO_CLIENT_ID:
        raise HTTPException(status_code=503, detail="Cognito not configured (local dev mode)")

    try:
        client = boto3.client("cognito-idp", region_name=_COGNITO_REGION)
        resp = client.initiate_auth(
            ClientId=_COGNITO_CLIENT_ID,
            AuthFlow="USER_PASSWORD_AUTH",
            AuthParameters={"USERNAME": request.username, "PASSWORD": request.password},
        )
        auth = resp["AuthenticationResult"]
        return TokenResponse(
            access_token=auth["IdToken"],
            token_type="Bearer",
            expires_in=auth.get("ExpiresIn", 3600),
        )
    except ClientError as e:
        code = e.response["Error"]["Code"]
        if code in ("NotAuthorizedException", "UserNotFoundException"):
            raise HTTPException(status_code=401, detail="Incorrect credentials.")
        logger.error("Cognito error: %s", e)
        raise HTTPException(status_code=502, detail="Auth service error.")
