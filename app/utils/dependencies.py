"""
app/utils/dependencies.py
──────────────────────────
Reusable FastAPI dependency functions.

The most important one is ``get_current_user``, which protects any route
that requires a valid JWT bearer token.
"""

from __future__ import annotations

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.exceptions import CredentialsException
from app.core.logging import get_logger
from app.core.security import decode_access_token
from app.database.session import get_db
from app.models.user import User
from app.services.auth_service import get_user_by_id

logger = get_logger(__name__)

# FastAPI security scheme — extracts "Bearer <token>" from the Authorization header
_bearer_scheme = HTTPBearer(auto_error=True)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    FastAPI dependency that validates a JWT and returns the current user.

    Inject this into any protected route::

        @router.get("/protected")
        def protected_route(user: User = Depends(get_current_user)):
            return {"hello": user.username}

    Raises
    ------
    CredentialsException (HTTP 401)
        If the token is missing, malformed, expired, or the user no longer exists.
    """
    token = credentials.credentials

    try:
        payload = decode_access_token(token)
        user_id_str: str | None = payload.get("sub")
        if user_id_str is None:
            raise CredentialsException("Token payload is missing 'sub' claim.")
        user_id = int(user_id_str)
    except (JWTError, ValueError) as exc:
        logger.warning("JWT validation failed: %s", exc)
        raise CredentialsException() from exc

    user = get_user_by_id(user_id, db)
    if user is None:
        logger.warning("Token valid but user id=%d not found or inactive.", user_id)
        raise CredentialsException("User not found or account is disabled.")

    return user
