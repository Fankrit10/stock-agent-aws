"""
FastAPI dependency for Cognito JWT auth.

Usage in a route:
    from auth import get_current_user
    @router.post("/query")
    async def query(request: QueryRequest, user=Depends(get_current_user)):
        ...

When COGNITO_USER_POOL_ID is not set (local dev), get_current_user returns
a guest identity so the API still works without Cognito deployed.
"""
import logging
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .cognito import verify_token, get_username, _is_cognito_configured

logger = logging.getLogger(__name__)

_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> dict:
    """
    Require a valid Cognito Bearer token.

    Returns the decoded JWT claims dict.
    When Cognito is not configured, accepts any request (dev mode).
    """
    # ── Dev / local mode: Cognito not deployed yet ──────────────────────────
    if not _is_cognito_configured():
        logger.warning("Cognito not configured — auth skipped (dev mode)")
        return {"sub": "dev-user", "cognito:username": "dev-user", "dev_mode": True}

    # ── Production: require Bearer token ────────────────────────────────────
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        claims = verify_token(credentials.credentials)
        logger.info(f"Authenticated user: {get_username(claims)}")
        return claims
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> Optional[dict]:
    """
    Same as get_current_user but returns None instead of 401 when no token provided.
    Useful for endpoints that work both authenticated and anonymous.
    """
    if not credentials:
        return None
    try:
        return await get_current_user(credentials)
    except HTTPException:
        return None
