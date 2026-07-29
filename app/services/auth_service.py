"""
app/services/auth_service.py
─────────────────────────────
Business logic for user registration and authentication.

This service layer is deliberately kept thin for Phase 1.
It sits between the route handlers and the database, keeping routes clean.
"""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    InvalidCredentialsException,
    UserAlreadyExistsException,
)
from app.core.logging import get_logger
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.schemas.user import TokenResponse, UserRegisterRequest

logger = get_logger(__name__)


def register_user(payload: UserRegisterRequest, db: Session) -> User:
    """
    Create a new user account.

    Parameters
    ----------
    payload:
        Validated registration data from the request body.
    db:
        Active SQLAlchemy session.

    Returns
    -------
    User
        The newly created (and committed) ORM instance.

    Raises
    ------
    UserAlreadyExistsException
        If the username or email is already taken.
    """
    # Check for duplicate username
    existing_username = db.query(User).filter(User.username == payload.username).first()
    if existing_username:
        logger.warning("Registration failed: username '%s' already exists.", payload.username)
        raise UserAlreadyExistsException(field="username")

    # Check for duplicate email
    existing_email = db.query(User).filter(User.email == payload.email).first()
    if existing_email:
        logger.warning("Registration failed: email '%s' already exists.", payload.email)
        raise UserAlreadyExistsException(field="email")

    new_user = User(
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    logger.info("New user registered: id=%d username=%s", new_user.id, new_user.username)
    return new_user


def authenticate_user(username: str, password: str, db: Session) -> TokenResponse:
    """
    Validate credentials and return a JWT access token.

    Parameters
    ----------
    username:
        The username to look up.
    password:
        Plain-text password supplied by the client.
    db:
        Active SQLAlchemy session.

    Returns
    -------
    TokenResponse
        JWT access token + metadata.

    Raises
    ------
    InvalidCredentialsException
        If the user does not exist, is inactive, or the password is wrong.
    """
    user: User | None = db.query(User).filter(User.username == username).first()

    if not user or not user.is_active:
        logger.warning("Login attempt for unknown/inactive user: '%s'.", username)
        raise InvalidCredentialsException()

    if not verify_password(password, user.password_hash):
        logger.warning("Login failed – wrong password for user: '%s'.", username)
        raise InvalidCredentialsException()

    expire_delta = timedelta(minutes=settings.jwt_access_token_expire_minutes)
    token = create_access_token(subject=user.id, expires_delta=expire_delta)

    logger.info("User authenticated: id=%d username=%s", user.id, user.username)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.jwt_access_token_expire_minutes * 60,
    )


def get_user_by_id(user_id: int, db: Session) -> User | None:
    """Return a User ORM instance by primary key, or None."""
    return db.query(User).filter(User.id == user_id, User.is_active == True).first()  # noqa: E712
