"""
app/core/security.py
────────────────────
Password hashing (bcrypt via passlib) and JWT token handling.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# ── passlib / bcrypt 4.x compatibility shim ───────────────────────────────────
# passlib 1.7.4 reads `bcrypt.__about__.__version__` during backend detection,
# but bcrypt 4.x removed the `__about__` sub-module.  This shim re-exposes the
# version so passlib can find it without printing a "(trapped) error" warning.
try:
    import bcrypt as _bcrypt_mod
    import bcrypt  # noqa: F401

    if not hasattr(_bcrypt_mod, "__about__"):
        import types

        _about = types.ModuleType("bcrypt.__about__")
        _about.__version__ = _bcrypt_mod.__version__
        _bcrypt_mod.__about__ = _about  # type: ignore[attr-defined]
except Exception:
    pass  # Safe to ignore; passlib will fall back gracefully


# ── Password hashing context ──────────────────────────────────────────────────
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    """Return the bcrypt hash of *plain_password*."""
    return _pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Return ``True`` if *plain_password* matches *hashed_password*."""
    return _pwd_context.verify(plain_password, hashed_password)


# ── JWT helpers ───────────────────────────────────────────────────────────────

def create_access_token(
    subject: str | int,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create a signed JWT access token.

    Parameters
    ----------
    subject:
        The principal claim (typically a user id or username).
    expires_delta:
        Optional override for expiry; defaults to
        ``JWT_ACCESS_TOKEN_EXPIRE_MINUTES`` from settings.

    Returns
    -------
    str
        Encoded JWT string.
    """
    now = datetime.now(tz=timezone.utc)
    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.jwt_access_token_expire_minutes)
    )

    payload = {
        "sub": str(subject),
        "iat": now,
        "exp": expire,
    }

    token = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    logger.debug("JWT created for subject=%s exp=%s", subject, expire.isoformat())
    return token


def decode_access_token(token: str) -> dict:
    """
    Decode and validate a JWT access token.

    Returns
    -------
    dict
        The decoded payload.

    Raises
    ------
    JWTError
        If the token is invalid, expired, or tampered with.
    """
    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )
    return payload
