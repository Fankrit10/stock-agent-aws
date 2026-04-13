"""
Cognito JWT verification.

Downloads the JWKS from Cognito and verifies incoming Bearer tokens.
Falls back gracefully when COGNITO_USER_POOL_ID / COGNITO_CLIENT_ID are not set
(local dev without Cognito deployed).
"""
import os
import logging
from functools import lru_cache
from typing import Optional

import httpx
from jose import jwt, JWTError, ExpiredSignatureError

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Config (read from env, same values CDK exports)
# ---------------------------------------------------------------------------
COGNITO_REGION = os.getenv("COGNITO_REGION", os.getenv("AWS_REGION", "us-east-1"))
COGNITO_USER_POOL_ID = os.getenv("COGNITO_USER_POOL_ID", "")
COGNITO_CLIENT_ID = os.getenv("COGNITO_CLIENT_ID", "")


def _is_cognito_configured() -> bool:
    return bool(COGNITO_USER_POOL_ID and COGNITO_CLIENT_ID)


@lru_cache(maxsize=1)
def _get_jwks() -> dict:
    """Fetch and cache Cognito JWKS (called once per process)."""
    jwks_url = (
        f"https://cognito-idp.{COGNITO_REGION}.amazonaws.com"
        f"/{COGNITO_USER_POOL_ID}/.well-known/jwks.json"
    )
    logger.info(f"Fetching Cognito JWKS from {jwks_url}")
    response = httpx.get(jwks_url, timeout=10)
    response.raise_for_status()
    return response.json()


def verify_token(token: str) -> dict:
    """
    Verify a Cognito JWT and return its claims.

    Raises:
        ValueError: token invalid, expired, or Cognito not configured
    """
    if not _is_cognito_configured():
        raise ValueError(
            "Cognito is not configured (COGNITO_USER_POOL_ID / COGNITO_CLIENT_ID missing)"
        )

    try:
        jwks = _get_jwks()
        # Decode header to get kid, then verify full token
        header = jwt.get_unverified_header(token)
        key = next(
            (k for k in jwks["keys"] if k["kid"] == header["kid"]),
            None,
        )
        if key is None:
            raise ValueError("Public key not found in JWKS")

        issuer = (
            f"https://cognito-idp.{COGNITO_REGION}.amazonaws.com/{COGNITO_USER_POOL_ID}"
        )
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience=COGNITO_CLIENT_ID,
            issuer=issuer,
        )
        return claims

    except ExpiredSignatureError:
        raise ValueError("Token has expired")
    except JWTError as e:
        raise ValueError(f"Invalid token: {e}")


def get_username(claims: dict) -> str:
    """Extract username from Cognito claims."""
    return claims.get("cognito:username") or claims.get("username") or claims.get("sub", "unknown")
