"""
app/api/routes/auth.py
───────────────────────
Authentication routes:
  POST /auth/register  – create a new account
  POST /auth/login     – obtain a JWT token
  GET  /auth/me        – return the current user's profile (protected)
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.database.session import get_db
from app.models.user import User
from app.schemas.user import (
    TokenResponse,
    UserLoginRequest,
    UserMeResponse,
    UserRegisterRequest,
    UserResponse,
)
from app.services.auth_service import authenticate_user, register_user
from app.utils.dependencies import get_current_user

logger = get_logger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description=(
        "Create a new LogPulse user account. "
        "Username and email must be unique. "
        "The password is hashed with bcrypt before storage."
    ),
)
def register(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
) -> UserResponse:
    user = register_user(payload, db)
    logger.info("Registration endpoint: new user id=%d", user.id)
    return user  # type: ignore[return-value]


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Log in and obtain a JWT",
    description=(
        "Validate credentials and return a signed JWT access token. "
        "Include the token in the ``Authorization: Bearer <token>`` header "
        "on subsequent requests."
    ),
)
def login(
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    return authenticate_user(payload.username, payload.password, db)


@router.get(
    "/me",
    response_model=UserMeResponse,
    status_code=status.HTTP_200_OK,
    summary="Get the current user's profile",
    description="Returns the authenticated user's profile. Requires a valid Bearer token.",
)
def me(current_user: User = Depends(get_current_user)) -> UserMeResponse:
    logger.debug("Profile requested by user id=%d", current_user.id)
    return current_user  # type: ignore[return-value]
